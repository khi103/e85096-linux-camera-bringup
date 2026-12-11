import ast,importlib.util,io,pathlib,tempfile,types,zipfile
from unittest.mock import patch
root=pathlib.Path('/mnt/data')
def load(n):
    p=root/(n+'.py');s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('e850-gpu-module-path-fix');b=load('e850-platform-acceptance');old=b.prior((root/(b.PRIOR+'.zip')).read_bytes());raw=(root/(m.PRIOR+'.zip')).read_bytes();k,_,mf=m.previous(b,raw,old);props=m.props_from_archive(b,(root/'e850-inputs'/b.ARCH).read_bytes());rows=b.records(k);assert len(rows)==2065 and k.startswith(old)
for bad in (raw[:-1],raw[:40]+bytes([raw[40]^1])+raw[41:]):
    try:m.previous(b,bad,old)
    except RuntimeError:pass
    else:raise AssertionError('bad archive accepted')
src=m.target_code(b,mf['bootargs_trial'],('fimc_is',),props);tree=ast.parse(src);ns={'__name__':'fixture','__file__':'/tmp/mock/resume-run.py'}
const={'OLD_STAGE','BOOT','LAST','KMSG_SHA','KO_SHA','RUN_SHA','INNER_SHA','REL','EXPECTED','REQUIRED','FAULT','BENIGN','WORKER','LATEST_STAGE','LATEST_INNER','GPU_PROPS','MODULES','FAILED_STAGE','FAILED_INNER'}
for node in tree.body:
    if isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef)) or isinstance(node,ast.Assign) and all(isinstance(t,ast.Name) and t.id in const for t in node.targets):exec(compile(ast.Module(body=[node],type_ignores=[]),'fixture','exec'),ns)
with tempfile.TemporaryDirectory() as td:
    p=pathlib.Path(td)/'mali@11500000';p.mkdir()
    for n,h in props.items():(p/n).write_bytes(bytes.fromhex(h))
    ns['check_gpu_dt'](p)
    for n,data in [('physical-memory-group-manager',b'\0\0\0\x01'),('status',b'disabled\0'),('gpu_tmu_control',b'\0'*4),('reg',b'\0'*12)]:
        q=p/n;oldval=q.read_bytes() if q.exists() else None;q.write_bytes(data)
        try:ns['check_gpu_dt'](p)
        except RuntimeError:pass
        else:raise AssertionError('bad DT accepted '+n)
        if oldval is None:q.unlink()
        else:q.write_bytes(oldval)
    ns['check_gpu_dt'](p)
def trial(seq,ok):
    o=object.__new__(ns['Monitor']);o.old=rows;o.last=None;o.seen=False;o.total=len(k);o.out=io.BytesIO();o.fd=4;it=iter(seq)
    def rd(*a):
        try:return next(it)
        except StopIteration:raise BlockingIOError
    with patch.object(ns['os'],'read',rd),patch.dict(ns,{'read':lambda p:m.BOOT if 'boot_id' in p else '12288'}):
        try:o.drain();good=True
        except RuntimeError:good=False
    assert good==ok
new=b'6,2065,136400000,-;normal debug: test\n'
trial([r[1] for r in rows[1900:]]+[new],True)
for seq in ([new],[rows[-1][1],new.replace(b'2065',b'2066')],[rows[-1][1],new,new],[rows[-1][1],new.replace(b'normal debug: test',b'Memory group manager is not ready')],[rows[-1][1],new.replace(b'normal debug: test',b'GPU fault')]):trial(seq,False)
print('PASS exact previous archive/DT/source, 2 archive negatives, 4 DT negatives, 1 overlap positive/5 negatives, target syntax. Actual WSL and board NOT RUN.')

# Real STOP evidence, plus merged-/usr fixture and exact identity checks.
m.failed_evidence(b,(root/(m.FAILED+'.zip')).read_bytes(),k)
with tempfile.TemporaryDirectory() as td:
    t=pathlib.Path(td); real=t/'usr/lib/modules'/b.REL;real.mkdir(parents=True);(t/'lib').symlink_to(t/'usr/lib',target_is_directory=True)
    v={'path':'kernel/test.ko','bytes':4,'sha256':m.sha(b'test')};p=real/v['path'];p.parent.mkdir();p.write_bytes(b'test')
    alias=t/'lib/modules'/b.REL
    assert (alias/v['path']).resolve() != alias/v['path'] # old gate rejects this valid file
    # Exercise the exact root guard with path construction mapped to fixture.
    def mapped(path):
        path=pathlib.Path(path)
        return t/path.relative_to('/') if path.is_absolute() and not path.is_relative_to(t) else path
    with patch.dict(ns,{'P':mapped}):
        assert ns['module_root'](alias)==real
        assert ns['module_identity'](real,'test',v)==p
        def rejects(fn):
            try:fn()
            except (RuntimeError,OSError):return
            raise AssertionError('invalid file/root accepted')
        p.write_bytes(b'bad!');rejects(lambda:ns['module_identity'](real,'test',v))
        p.write_bytes(b'testx');rejects(lambda:ns['module_identity'](real,'test',v))
        p.unlink();rejects(lambda:ns['module_identity'](real,'test',v))
        outside=t/'outside';outside.write_bytes(b'test');p.symlink_to(outside);rejects(lambda:ns['module_identity'](real,'test',v))
        p.unlink();p.parent.rmdir();other=t/'other';other.mkdir();(other/'test.ko').write_bytes(b'test');p.parent.symlink_to(other,target_is_directory=True);rejects(lambda:ns['module_identity'](real,'test',v))
        unexpected=t/'otherroot/modules'/b.REL;unexpected.mkdir(parents=True);rejects(lambda:ns['module_root'](unexpected))
print('PASS actual GPU STOP, old merged-/usr false rejection reproduced, fixed root/identity positive and six negative cases. No actual WSL/target.')

import ast,copy,gzip,hashlib,importlib.util,io,json,re,tarfile,tempfile,zipfile
from pathlib import Path
R=Path('/mnt/data')
def load(name):
 s=importlib.util.spec_from_file_location(name,R/(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('e850-install-autonomous-trial');prep=load('e850-prepare-autonomous-platform');base=load('e850-platform-acceptance');m.P=R
k=m.latest(base);assert len(base.records(k))==2098
with zipfile.ZipFile(R/(prep.PRIOR+'.zip')) as z:mf=json.loads(z.read('boot-input-manifest.json'))
with zipfile.ZipFile(R/(prep.CAM+'.zip')) as z:cam=zipfile.ZipFile(io.BytesIO(z.read('target-result.zip'))).read('runtime.log').decode()
with zipfile.ZipFile(R/(prep.GPU+'.zip')) as z:gpu=json.loads(zipfile.ZipFile(io.BytesIO(z.read('target-result.zip'))).read('acceptance.json'))
with zipfile.ZipFile(R/'e850-inputs'/prep.ARCH) as z:graph=json.loads(z.read('module-graph.json'))
# Synthetic module bytes; actual exact input package is on WSL. Use real manifest/order/bootargs and source.
files={n:('fixture '+n).encode() for n in mf['files']};snapshot=b'x'*16712;prep.SNAP_SHA=m.sha(snapshot);prep.KO_SHA=m.sha(files['camera/fimc-is.ko']);out,manifest=prep.package(files,mf,graph,cam,gpu,snapshot)
def tar(data):
 o=io.BytesIO()
 with tarfile.open(fileobj=o,mode='w:gz') as t:
  for n,b in data.items():i=tarfile.TarInfo(n);i.size=len(b);t.addfile(i,io.BytesIO(b))
 return o.getvalue()
raw=tar(out);f,mm=m.members(raw,m.sha(raw));assert len(out)==29
expected=mf['bootargs_trial'];d=m.adapt(prep,f,mm,expected);s=d['startup.py'].decode();u=d['e850-platform.service'].decode();assert 'args==PLAN[\'bootargs\']' in s and 'e850.platform=1' not in s
assert 'ConditionKernelCommandLine=maxcpus=8\nConditionKernelCommandLine=e850.core_test=1' in u and 'Restart=no' in u and 'ConditionPathExists=/opt/e850-platform/authorized' in u
assert 'self.raw.write(b)' in s and 'open(\'xb\')' in s;compile(s,'startup','exec')
# Unit gate and exact cmdline: verified saved one-core profile cannot match.
def unit_gate(args):return all(x in args.split() for x in ('maxcpus=8','e850.core_test=1'))
assert unit_gate(expected) and not unit_gate(expected.replace('maxcpus=8','maxcpus=1')) and not unit_gate(expected.replace('e850.core_test=1',''))
for data in ({**out,'unknown':b'x'},{**out,'camera/fimc-is.ko':b'bad'}, {n:b for n,b in out.items() if n!='manifest.json'}):
 try:m.members(tar(data))
 except RuntimeError:pass
 else:raise AssertionError('invalid tar accepted')
for args in (expected+' extra=1',expected.replace('maxcpus=8','maxcpus=1')):
 try:m.adapt(prep,f,mm,args)
 except RuntimeError:pass
 else:raise AssertionError('bad bootargs accepted')
for member in ('deployment/opt/e850-platform/startup.py','deployment/etc/systemd/system/e850-platform.service'):
 bad=dict(f);bad[member]+=b'\n# changed'
 try:m.adapt(prep,bad,mm,expected)
 except RuntimeError:pass
 else:raise AssertionError('bad source accepted')
required=tuple(prep.ORDER)+('e850_tmu_init_read',);src=m.install_code(base,expected,d,required);compile(src,'installer','exec');assert len(gzip.compress(src,mtime=0))<65536
assert "raw=(P(GPU_STAGE)/'kernel.kmsg').read_bytes()" in src.decode();assert 'LAST=2097\n' in src.decode()
compile(m.COLLECT,'collector','exec')
# Execute the real new-file put helper on a temporary directory (no target files).
ns={'need':m.need,'os':__import__('os'),'hashlib':hashlib,'ident':lambda p:[p.stat().st_size,m.sha(p.read_bytes())]}
for n in ast.parse(m.INSTALL).body:
 if isinstance(n,ast.FunctionDef) and n.name in ('absent','put'):exec(compile(ast.Module(body=[n],type_ignores=[]),'helper','exec'),ns)
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'file';ns['put'](p,b'payload',0o600);assert p.read_bytes()==b'payload'
 for candidate in (p,Path(td)/'link'):
  if candidate!=p:candidate.symlink_to(Path(td)/'missing')
  try:ns['put'](candidate,b'overwrite',0o600)
  except RuntimeError:pass
  else:raise AssertionError('overwrite accepted')
# AST check real entrypoint, approval before installation, child guard before reboot.
t=ast.parse((R/'e850-install-autonomous-trial.py').read_text());func={n.name:ast.get_source_segment((R/'e850-install-autonomous-trial.py').read_text(),n) for n in t.body if isinstance(n,ast.FunctionDef)}
assert func['session'].index('m.approve(')<func['session'].index("'--install',180")<func['session'].index('m.child(')
assert func['worker'].index("'--guard'")<func['worker'].index('b.wait_reboot')<func['worker'].index('probe.fresh_boot')
assert "['systemctl','enable','e850-platform.service']" in m.INSTALL and '--now' not in m.INSTALL
print('ACTUAL_GPU_2098_RECORDS_AND_MODULE_ORDER_PASS; SYNTHETIC_29_MEMBER_PACKAGE_AND_ADAPT_PASS; 7 NEGATIVE_ARCHIVE_PROFILE_SOURCE_CASES_PASS; NO_OVERWRITE_2_NEGATIVES_PASS; APPROVAL_WORKER_CALL_ORDER_AND_COMPILE_PASS; ACTUAL_WSL_SERVICE_NOT_RUN')

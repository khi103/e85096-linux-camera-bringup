#!/usr/bin/env python3
"""Local actual failure/config/ABI replay and synthetic unused-header guards."""
import ast, importlib.util, json, subprocess, sys, tempfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('pm',ROOT/'e850-resume-wlbt-bluez-pm.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
neg=0
def reject(f):
    global neg
    try:f()
    except (RuntimeError,FileExistsError,UnicodeDecodeError):neg+=1
    else:raise AssertionError('Expected rejection')
raw=(ROOT/m.FAIL2).read_bytes();old=(ROOT/m.FAIL).read_bytes();line=next(l for l in raw.decode().splitlines() if l.startswith('RESUME_WORK '));work=Path(line.split(' ',1)[1]);m.P=Path('/mnt/c/Users/Public')
tail=m.compile_stop(raw,work);assert len(tail)==12000
assert 'configuration written to .config' in m.prior_stop(old,work)
reject(lambda:m.compile_stop(raw+b'x',work));reject(lambda:m.compile_stop(raw,work.with_name('wrong')))
reject(lambda:m.prior_stop(old+b'x',work))
# Replay the existing exact archived baseline rather than inventing symbol data.
archive=ROOT/'residual-inputs'/m.EVID
cfg,sym,graph=m.evidence(archive.read_bytes());rows,ex,filtered=m.split_exports(sym)
assert len(rows)==15329 and len(graph['modules'])==144 and len(ex)==4
candidate=cfg.replace(b'# CONFIG_SCSC_BT_BLUEZ is not set',b'CONFIG_SCSC_BT_BLUEZ=m')
m.config_delta(cfg,candidate)
reject(lambda:m.config_delta(cfg,cfg));reject(lambda:m.config_delta(cfg,candidate.replace(b'CONFIG_SCSC_BT_BLUEZ=m',b'CONFIG_SCSC_BT_BLUEZ=y')))
# Linux compile fixture: missing header must fail, exact unused include removal
# must restore compilation. Actual vendor C was not supplied to this test.
prefix=b'\n'*23;inc=m.OLD_HEADER+b'\n';suffix=b'int f(void) { return 0; }\n';data=prefix+inc+suffix
out=m.unused_header_fix(data,{})
assert out==prefix+suffix
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'t.c';p.write_bytes(data)
    def compile_rc():return subprocess.run(['cc','-fsyntax-only',str(p)],capture_output=True).returncode
    assert compile_rc()!=0;p.write_bytes(out);assert compile_rc()==0
    # Comments, strings and line-spliced comments are not actual uses.
    comment=b'/* wake_lock(x); */\n// wake_unlock(x) \\\n wake_lock(y)\nconst char *msg="wake_lock";\n'
    assert m.unused_header_fix(prefix+inc+comment+suffix,{})==prefix+comment+suffix
    for code in [b'struct wake_lock lock;\n',b'wake_lock_init(&l,WAKE_LOCK_SUSPEND,"x");\n',b'wake_unlock(&l);\n',b'has_wake_lock(0);\n',b'wake_\\\nlock(&l);\n',b'#define FN wake_ ## lock\n',b'#if 0\nwake_lock(&l);\n#endif\n']:
        reject(lambda code=code:m.unused_header_fix(prefix+inc+code,{}))
    reject(lambda:m.unused_header_fix(data,{'other.h':b'struct wake_lock l;'}))
    reject(lambda:m.unused_header_fix(data,{'other.h':b'#include <linux/wakelock.h>\n'}))
    reject(lambda:m.unused_header_fix(b'\n'+data,{}));reject(lambda:m.unused_header_fix(data+inc,{}))
    z=Path(d)/'result.zip';m.write_evidence(z,{'source/t.c':data},b'STOP: example\n',1)
    with zipfile.ZipFile(z) as f:
        mf=json.loads(f.read('manifest.json'));assert mf['rc']==1 and mf['runtime']=='NOT_RUN' and f.read('source/t.c')==data and f.testzip() is None
    reject(lambda:m.write_evidence(z,{},b'test',0))
# Inspect entrypoint: one existing build call, no modules_prepare/olddefconfig.
a=ast.parse((ROOT/'e850-resume-wlbt-bluez-pm.py').read_text());main=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name=='main');build=[n for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='build'];assert len(build)==1 and 'modules' in ast.unparse(build[0]) and 'modules_prepare' not in ast.unparse(build[0])
print('ACTUAL_FAILURE_TAIL_CONFIG_SYMBOL_REPLAY_PASS; synthetic C unused header/ZIP/entrypoint PASS; rejects='+str(neg))

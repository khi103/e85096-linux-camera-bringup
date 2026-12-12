#!/usr/bin/env python3
"""Local fixtures; exact prior result and actual installation manifest, synthetic workspaces/CPIO/tar."""
import ast, gzip, importlib.util, io, json, os, pathlib, shutil, stat, subprocess, tarfile, tempfile, types, zipfile
from pathlib import Path
base=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bootcore',base/'e850-preserve-boot-core.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
h=m.load_helper(base)
cfg,sym=m.prior(h,base)
assert len(m.exports(sym,'ems'))==19 and len(m.exports(sym,'exynos_thermal'))==5 and len(m.exports(sym,'gpu_cooling'))==8
ref=base/'core-reference'
actual=m.installed_manifest(h,ref)
pre=(ref/m.PREP).read_bytes();inst=(ref/m.INSTALL).read_bytes()
assert m.sha(pre)==m.PREP_SHA and m.sha(inst)==m.INSTALL_SHA
pt,it=ast.parse(pre),ast.parse(inst)
prep=types.SimpleNamespace(**{n:m.literal(pt,n) for n in ('STARTUP','UNIT','KO_SHA','SNAP_SHA')})
prep.ORDER=m.literal(pt,'STARTUP')[:0].split() # replace with actual literal order below
order=[a.value for a in pt.body if isinstance(a,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ORDER' for t in a.targets)][0]
prep.ORDER=ast.literal_eval(order.func.value).split()
prefix='deployment/opt/e850-platform/'
args='maxcpus=8 e850.core_test=1';plan=json.dumps({'bootargs':args,'modules':[{'name':n} for n in prep.ORDER]}).encode()
# Actual adapter and exact text hash replay; binary/plan fixtures are synthetic.
files={prefix+'startup.py':prep.STARTUP.encode(),'deployment/etc/systemd/system/e850-platform.service':prep.UNIT.encode(),prefix+'startup-plan.json':plan,prefix+'fimc-is.ko':b'provider',prefix+'snapshot.ko':b'snapshot'}
prep.KO_SHA=m.sha(b'provider');prep.SNAP_SHA=m.sha(b'snapshot')
ns={'need':m.need,'sha':m.sha,'json':json,'AUTH':m.literal(it,'AUTH')}
exec(compile(ast.Module(body=[n for n in it.body if isinstance(n,ast.FunctionDef) and n.name in {'once','adapt'}],type_ignores=[]),'adapter','exec'),ns)
a=ns['adapt'](prep,files,{'activation_order':prep.ORDER},args)
for n in ('startup.py','e850-platform.service'):assert m.ident(a[n])==actual[n],n
rejects=0
def reject(f):
    global rejects
    try:f()
    except (RuntimeError,ValueError,OSError,EOFError,KeyError):rejects+=1
    else:raise AssertionError('expected rejection')

def put(root,n,b):
    p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);return p

def cpio(root):
    return gzip.compress(subprocess.run(['cpio','-o','-H','newc'],cwd=root,input=b'.\n./init\n./bin\n./bin/link\n./core\n./core/ems.ko\n./core/exynos_thermal.ko\n',capture_output=True,check=True).stdout)

with tempfile.TemporaryDirectory() as d:
    w=Path(d);cp=w/'cpio';cp.mkdir();put(cp,'init',b'#!/bin/sh\nexit 0\n');put(cp,'core/ems.ko',b'ems');put(cp,'core/exynos_thermal.ko',b'tmu');(cp/'bin').mkdir();(cp/'bin/link').symlink_to('../init')
    raw=cpio(cp);rows,content=m.cpio_entries(raw);assert len(rows)==7 and content['core/ems.ko']==b'ems' and next(x for x in rows if x['path']=='bin/link')['link_target']=='../init'
    un=gzip.decompress(raw);reject(lambda:m.cpio_entries(gzip.compress(b'bad')));reject(lambda:m.cpio_entries(gzip.compress(un[:100])));reject(lambda:m.cpio_entries(gzip.compress(un+b'X')));reject(lambda:m.cpio_entries(gzip.compress(un.replace(b'init\0',b'/bad\0',1))))
    # Test same read-only core function with real Git and actual baseline config/exports.
    root=w/'out';t=root/m.CORE_DIR/'vendor-src';t.mkdir(parents=True);subprocess.run(['git','init','-q',str(t)],check=True)
    put(t,m.EMS+'sysbusy.c',b'old');put(t,m.EMS+'profile.c',b'old');subprocess.run(['git','-C',str(t),'add','.'],check=True);subprocess.run(['git','-C',str(t),'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture'],check=True)
    m.HEAD=h.git(t,'rev-parse','HEAD').decode().strip();m.CORE_FILES={'sysbusy.c':m.sha(b'new'),'profile.c':m.sha(b'new')}
    for n in m.CORE_FILES:put(t,m.EMS+n,b'new')
    # Build output ignored as it is in the real kernel repository.
    (t/'.git/info/exclude').write_text('*.ko\nModule.symvers\n')
    m.CORE_FULL=m.sha(b'full-ems');put(t,m.EMS+'ems.ko',b'full-ems');put(t,m.EMS+'Module.symvers',b''.join(l for l in sym.splitlines(keepends=True) if b'kernel/sched/ems/ems\t' in l))
    build=root/m.CORE_DIR/'build';put(build,'.config',cfg);put(build,'Module.symvers',sym);put(build,'include/config/kernel.release',(m.REL+'\n').encode())
    data,meta=m.core(h,root,cfg,sym);assert meta['status']=='CAPTURED_PRIVATE' and b'+new' in data['source.patch']
    put(t,m.EMS+'profile.c',b'bad');reject(lambda:m.core(h,root,cfg,sym));put(t,m.EMS+'profile.c',b'new')
    put(t,m.EMS+'ems.ko',b'bad');reject(lambda:m.core(h,root,cfg,sym));put(t,m.EMS+'ems.ko',b'full-ems')
    put(build,'.config',cfg+b'CONFIG_FAKE=y\n');reject(lambda:m.core(h,root,cfg,sym));put(build,'.config',cfg)
    put(t,m.EMS+'Module.symvers',b'');reject(lambda:m.core(h,root,cfg,sym));put(t,m.EMS+'Module.symvers',b''.join(l for l in sym.splitlines(keepends=True) if b'kernel/sched/ems/ems\t' in l))
    put(t,'unknown.c',b'new');reject(lambda:m.core(h,root,cfg,sym));(t/'unknown.c').unlink()
    # Exact external thermal layout from STEP55 retained runner, synthetic source bytes.
    tw=root/m.TMU_DIR;td=tw/'thermal/samsung';td.mkdir(parents=True)
    for n in ('exynos_tmu_v2.c','exynos_acpm_tmu.c','cpu_cooling.c','Makefile'):put(td,n,n.encode())
    for n in ('thermal_core.h','thermal_netlink.h','thermal_hwmon.h'):put(td.parent,n,n.encode())
    m.TMU_SRC=m.sha(b'exynos_tmu_v2.c');m.TMU_MAKE=m.sha(b'Makefile');m.TMU_FULL=m.sha(b'full-tmu');m.TMU_COMPACT=m.sha(b'c'*179616)
    put(td,'exynos_thermal.ko',b'full-tmu');put(tw,'exynos_thermal.ko',b'c'*179616);put(td,'Module.symvers',b''.join(l for l in sym.splitlines(keepends=True) if b'drivers/thermal/samsung/exynos_thermal\t' in l))
    tb=root/m.TMU_PREP/'build';put(tb,'.config',cfg);put(tb,'Module.symvers',sym);put(tb,'include/config/kernel.release',(m.REL+'\n').encode())
    _,meta=m.thermal(h,root,cfg,sym);assert meta['parent_headers']==3
    (td.parent/'thermal_netlink.h').unlink();reject(lambda:m.thermal(h,root,cfg,sym));put(td.parent,'thermal_netlink.h',b'header')
    put(tb,'Module.symvers',b'');reject(lambda:m.thermal(h,root,cfg,sym));put(tb,'Module.symvers',sym)
    put(td,'Makefile',b'bad');reject(lambda:m.thermal(h,root,cfg,sym));put(td,'Makefile',b'Makefile')
    # Safe source-only adapter's rejection on changed anchor.
    changed=dict(files);changed[prefix+'startup.py']=b'bad';reject(lambda:ns['adapt'](prep,changed,{'activation_order':prep.ORDER},args))
    # Test archive round-trip and path policy on synthetic inputs.
    out={};h.add(out,'ems',data);assert 'ems/source.patch' in out
    reject(lambda:h.add(out,'ems',data))
    reject(lambda:h.add({},'ems',{'../bad':b'x'}))
    p=w/'result.zip'
    with zipfile.ZipFile(p,'x',zipfile.ZIP_DEFLATED) as z:
        for n,b in out.items():z.writestr(n,b)
    with zipfile.ZipFile(p) as z:assert z.testzip() is None and all(z.read(n)==b for n,b in out.items())
print('actual prior 51-member replay, 19/5/8 exports, actual installed manifest and two real adapted text hashes PASS; synthetic Git/thermal/GNU cpio/ZIP, '+str(rejects)+' rejection cases PASS; actual WSL/binary tar/kernel NOT_RUN')

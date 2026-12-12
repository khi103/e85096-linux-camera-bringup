#!/usr/bin/env python3
"""Actual latest archive replay, synthetic real Git and package fixtures. No WSL/target."""
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('collector',ROOT/'e850-preserve-release-inputs.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.prior_result(ROOT)
rejects=0

def reject(f):
    global rejects
    try:f()
    except (RuntimeError,subprocess.CalledProcessError):rejects+=1
    else:raise AssertionError('expected rejection')

def git(d,*args):return subprocess.check_output(['git','-C',str(d),*args])

with tempfile.TemporaryDirectory() as td:
    r=Path(td);w=r/'fixture';w.mkdir();src=w/'vendor-src';src.mkdir()
    git(src,'init','-q');(src/'driver.c').write_bytes(b'int x;\n');git(src,'add','.');git(src,'-c','user.name=Fixture','-c','user.email=f@example.invalid','commit','-qm','base')
    h=git(src,'rev-parse','HEAD').decode().strip();(src/'driver.c').write_bytes(b'int y;\n');patch=m.diff(src)
    assert m.snapshot(src,h,m.sha(patch))==(patch,{})
    new=src/'added.h';new.write_bytes(b'int z;\n');assert m.snapshot(src,h,m.sha(patch),lambda n:n=='added.h')[1]=={'added.h':b'int z;\n'}
    reject(lambda:m.snapshot(src,h,m.sha(patch)))
    reject(lambda:m.snapshot(src,'bad',m.sha(patch),lambda n:True))
    reject(lambda:m.snapshot(src,h,'bad',lambda n:True))
    new.unlink();new.symlink_to(src/'driver.c');reject(lambda:m.snapshot(src,h,m.sha(patch),lambda n:True));new.unlink()
    new=src/'private.pem';new.write_text('test');reject(lambda:m.snapshot(src,h,m.sha(patch),lambda n:True));new.unlink()
    reject(lambda:m.textbytes(b'-----BEGIN PRIVATE KEY-----\nfoo'))
    reject(lambda:m.textbytes(b'GIT binary patch\nfoo'))
    reject(lambda:m.rel('../other'))
    reject(lambda:m.paths(b'file'))
    cfg=b'CONFIG_MODULES=y\n# CONFIG_SMSC_PHY is not set\n';sym=b'0x12345678\tx\tvmlinux\tEXPORT_SYMBOL\n';b=w/'build';(b/'include/config').mkdir(parents=True);(b/'.config').write_bytes(cfg);(b/'Module.symvers').write_bytes(sym);(b/'include/config/kernel.release').write_text(m.REL+'\n');(b/'artifact').write_bytes(b'fake module')
    old_head=m.HEAD;m.HEAD=h
    data,meta=m.capture_kernel('kernel-base',r,('fixture',m.sha(patch),'build/artifact',m.sha(b'fake module')),cfg,sym)
    assert data['source.patch']==patch and meta['config_delta']=={}
    reject(lambda:m.capture_kernel('kernel-base',r,('fixture',m.sha(patch),'build/artifact','bad'),cfg,sym))
    (b/'.config').write_bytes(cfg+b'CONFIG_OTHER=y\n');reject(lambda:m.capture_kernel('kernel-base',r,('fixture',m.sha(patch),'build/artifact',m.sha(b'fake module')),cfg,sym));m.HEAD=old_head
    assert m.semantic(cfg,b'CONFIG_MODULES=y\nCONFIG_SMSC_PHY=m\n')=={'CONFIG_SMSC_PHY':['n','m']}
    # Same member format as real stabilized profile writer, no binary extraction.
    wanted={'candidate-unit/e850-residual-trial.service','NOT-INSTALLED.txt'}|{f'profiles/{k}/{n}' for k in ('ov5647','dvs') for n in ('startup.py','startup-plan.json','boot-profile.json')}
    f={n:b'fixture\n' for n in wanted};f['profiles/dvs/fimc-is.ko']=b'fake binary\0';f['manifest.json']=json.dumps({'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','files':{n:[len(x),m.sha(x)] for n,x in f.items()}}).encode();p=r/m.PROFILE
    with tarfile.open(p,'x:gz') as t:
        for n,x in f.items():i=tarfile.TarInfo(n);i.size=len(x);t.addfile(i,io.BytesIO(x))
    old=m.PROFILE_SHA;m.PROFILE_SHA=m.sha(p.read_bytes());result,meta=m.profile(r);assert set(result)==wanted|{'manifest.json'} and all(b'fake binary' not in x for x in result.values());m.PROFILE_SHA=old
    reject(lambda:m.profile(r))
    out={};m.add(out,'profile',result);reject(lambda:m.add(out,'profile',result));z=r/'output.zip';m.write_result(z,out,{'profile':meta})
    with zipfile.ZipFile(z) as zz:assert zz.testzip() is None and json.loads(zz.read('manifest.json'))['runtime']=='NOT_RUN'
    try:m.write_result(z,out,{})
    except FileExistsError:rejects+=1
    else:raise AssertionError('overwrite not rejected')
print('ACTUAL_LATEST_ZIP_REPLAY_PASS; synthetic Git source/config/profile/ZIP PASS; rejects='+str(rejects)+'; actual WSL/target NOT_RUN')

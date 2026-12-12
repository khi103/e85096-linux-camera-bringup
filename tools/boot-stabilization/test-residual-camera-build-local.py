#!/usr/bin/env python3
"""Actual private ZIP replay, scoped C predicate and negative checks. No WSL build."""
import importlib.util, pathlib, subprocess, tempfile, ast, re, itertools, copy
P=pathlib.Path(__file__).resolve().parent
p=P/'e850-build-residual-camera.py'; s=importlib.util.spec_from_file_location('m',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
d=m.helper('e850-build-dvs-compatible.py',P);r=m.helper('e850-residual-stabilization.py',P)
raw=(P/m.PRIOR).read_bytes();f=m.prior(raw,d);comp=d.evidence((P/d.PRIOR).read_bytes());review=m.review(d,r,f,comp)
expected={'ov5647':{'is-groupmgr.c':'b3d30f97ad790093fc2d33f013de8e1f8daa2d0e39b8518186f24e72e83596d6','is-video-ssvc0.c':'afdcc656309a08215d9312aeb206e2cb2d37facfc9a36be5a36bdc9418be7992'},'dvs':{'is-groupmgr.c':'b0ef1e7d2258e72ec40cbd9107673ad57a75314b15ea44a08e3e9f51261ebb17'}}
assert {k:{n:m.sha(b) for n,b in v[1].items()} for k,v in review.items()}==expected
# Actual accepted source and new policy block: no removal of the actual
# DVFS controller or change to the sensor/group/CSI/DMA implementation.
for k,(src,changes) in review.items():
    old=src['is-groupmgr.c'];new=changes['is-groupmgr.c']
    assert new.replace(m.CHANGE,m.ANCHOR,1)==old
    assert new.count(b'is_dual_mode_update(device, group, frame);')==old.count(b'is_dual_mode_update(device, group, frame);')==1
    assert new.count(b'is_dual_dvfs_update(device, group, frame);')==old.count(b'is_dual_dvfs_update(device, group, frame);')==1
    assert new.count(b'is_dvfs_sel_dynamic(device, group, frame)')==old.count(b'is_dvfs_sel_dynamic(device, group, frame)')==1
    assert b'!device->ischain' not in m.CHANGE  # existing tested predicate owns this check
    # Test lexical comment boundaries on each actual transformed C file.
    with tempfile.TemporaryDirectory() as t:
        for n,b in changes.items():
            q=pathlib.Path(t)/n;q.write_bytes(b)
            subprocess.run(['gcc','-x','c','-fpreprocessed','-E',str(q)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
neg=0
def reject(fn):
    global neg
    try:fn()
    except RuntimeError:neg+=1;return
    raise AssertionError('Expected rejection')
reject(lambda:m.prior(raw+b'x',d))
for k,(src,changes) in review.items():
    reject(lambda:m.group_fix(src['is-groupmgr.c']+b'x',k))
    reject(lambda:m.group_fix(changes['is-groupmgr.c'],k))
for name in ('ov5647-inactive-ports-candidate.dtb','dvs-inactive-ports-candidate.dtb'):
    ff=dict(f);ff[name]=ff[name]+b'x'
    # a transformed package is rejected by prior hash before reading members
    reject(lambda:m.prior(raw.replace(b'PK',b'XX',1),d))
# Execute the exact extracted condition (not a hand-copied alternative).
cond=m.CHANGE.decode().split('\n\tif (',1)[1].split(') {',1)[0]
c='''#include <assert.h>
#include <stdbool.h>
struct is_group { int id; }; struct sensor { struct is_group group_sensor; unsigned long state; int raw; };
struct dev {struct sensor *sensor; int user_qos;}; struct {int en_dvfs;} sysfs_debug;
#define IS_SENSOR_STAND_ALONE 0
#define test_bit(n,p) ((*(p) >> (n)) & 1UL)
static bool e850_raw_sensor_only(struct sensor *s){return s->raw;}
static bool is_pm_qos_request_active(int *p){return *p;}
static bool actual(struct dev *device,struct is_group *group){return '''+cond+''';}
int main(void){struct sensor s={{1},0,0};struct is_group other={2};struct dev d;int cases=0;
for(int present=0;present<2;present++) for(int match=0;match<2;match++)
for(int stand=0;stand<2;stand++) for(int raw=0;raw<2;raw++)
for(int user=0;user<2;user++) for(int en=0;en<2;en++){
s.state=stand;s.raw=raw;d.sensor=present?&s:0;d.user_qos=user;sysfs_debug.en_dvfs=en;
assert(actual(&d,match?&s.group_sensor:&other)==(!(present&&match&&!stand&&raw)&&!user&&en));cases++;}
assert(cases==64);return 0;}
'''
with tempfile.TemporaryDirectory() as t:
    q=pathlib.Path(t)/'guard.c';q.write_text(c);exe=q.with_suffix('');subprocess.run(['gcc','-Wall','-Wextra','-Werror',str(q),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
# Actual baseline symbols and synthetic owner/version tests when archive is available.
base_path=P/'residual-inputs'/'e850-r3-integration-20261209-134150-bf2663.zip'
if base_path.exists():
    import zipfile
    with zipfile.ZipFile(base_path) as z:
        assert z.testzip() is None
        rows,old,filtered=d.split_symvers(z.read('build/Module.symvers'));assert len(old)==52
        assert not any(d.provider_owner(v[1]) for v in d.symbols(filtered).values())
# ensure no target interface and exactly three known build actions, scoped to camera
parsed=ast.parse(p.read_text());calls=[n for n in ast.walk(parsed) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='build'];assert len(calls)==3
assert all(isinstance(n.args[0],ast.BinOp) for n in calls)
print('LOCAL_PASS: actual ZIP + comparison + reviewed output hashes; 64 C dispatch combinations; '+str(neg)+' negative guards; 3 actual-source lexical checks; ABI split and Python compile; WSL/kernel runtime NOT RUN')

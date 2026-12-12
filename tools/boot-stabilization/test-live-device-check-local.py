#!/usr/bin/env python3
"""Test with exact archived evidence/helpers; synthetic UAPI header only."""
import ast, glob, importlib.util, json, pathlib, tempfile, zipfile
ROOT=pathlib.Path(__file__).resolve().parent
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('live',ROOT/'e850-live-device-check.py')
base=load('base',ROOT/'live-helpers/e850-platform-acceptance.py');promote=load('promote',ROOT/'live-helpers/e850-promote-platform-default.py')
assert m.sha((ROOT/'live-helpers/e850-promote-platform-default.py').read_bytes())==m.PROMOTE_SHA
assert m.sha((ROOT/'live-helpers/e850-platform-acceptance.py').read_bytes())=='dbbf4698dc7eefb373d6ff20bf9d70c119a9328c40450b0e6b02f463d300c683'
prior=m.prior(next((ROOT/'previous-closure').glob('*maintenance*.zip')).read_bytes())
assert [n for n,_ in base.records(prior)]==list(range(m.LIVE_LAST+1))
with zipfile.ZipFile(next((ROOT/'core-reference').glob('*platform-default*.zip'))) as z:
    startup=z.read('startup.kmsg');assert m.sha(startup)==m.START_SHA and prior.startswith(startup)
with zipfile.ZipFile(next(ROOT.glob('e850-boot-core-*.zip'))) as z: plan=json.loads(z.read('installed-service/startup-plan.json'))
with zipfile.ZipFile(next((ROOT/'core-reference').glob('*autonomous-trial*.zip'))) as z: manifest=json.loads(z.read('deployment-manifest.json'))
required=[v['name'] for v in plan['modules']]+['e850_tmu_init_read'];promote.BOOT=m.BOOT;promote.LAST=m.LAST;promote.KMSG_SHA=m.START_SHA
code=m.target(promote,base,plan['bootargs'],manifest,required,{'ioctl':0x40108003})
compile(code,'composed target','exec');assert b"'LIVE_LAST'" not in code and b'LIVE_LAST=1850' in code and b"backup();print('DEFAULT_GUARD_PASS'" not in code
# Exact existing guard and latest prefix precede worker execution.
assert code.index(b'Latest actual maintenance prefix differs')<code.index(b'p=subprocess.Popen([sys.executable')
assert b"raw=P('/run/e850-platform-startup.kmsg').read_bytes()" in code
compile(m.target(promote,base,plan['bootargs'],manifest,required,{}),'blocked GPU target','exec')
with zipfile.ZipFile(next((ROOT/'previous-closure').glob('*residual*.zip'))) as z: core=z.read('source/gpu_timeout/drivers/gpu/arm/b_r38p1/mali_kbase_core_linux.c')
assert m.sha(core)==m.CORE_SHA
header=b'''#define KBASE_IOCTL_TYPE 0x80\nstruct kbase_ioctl_get_gpuprops {\n __u64 buffer;\n __u32 size;\n __u32 flags;\n};\n#define KBASE_IOCTL_GET_GPUPROPS \\\n _IOW(KBASE_IOCTL_TYPE, 3, struct kbase_ioctl_get_gpuprops)\n'''
with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);c=root/'drivers/gpu/arm/b_r38p1/mali_kbase_core_linux.c';c.parent.mkdir(parents=True);c.write_bytes(core);h=root/'include/uapi/gpu/arm/b_r38p1/mali_kbase_ioctl.h';h.parent.mkdir(parents=True);h.write_bytes(header)
    assert m.gpu_contract(root)['ioctl']==0x40108003
    rejects=0
    for broken in [header.replace(b'__u64 buffer',b'__u32 buffer'),header.replace(b', 3,',b', 4,'),header.replace(b'0x80',b'0x81'),header+header,header.replace(b'_IOW(',b'_IOR(')]:
        h.write_bytes(broken)
        try:m.gpu_contract(root)
        except RuntimeError:rejects+=1
        else:raise AssertionError('accepted malformed header')
    h.write_bytes(header);c.write_bytes(b'wrong')
    try:m.gpu_contract(root)
    except RuntimeError:rejects+=1
    else:raise AssertionError('accepted wrong core')
try:m.prior(b'wrong')
except RuntimeError:rejects+=1
else:raise AssertionError('accepted wrong evidence')
# Test source-level safety gate: no direct use of backup/boot controller or device writes.
for t in [m.CHILD,m.TAIL]:compile(t,'target component','exec')
assert 'O_RDONLY|os.O_CLOEXEC' in m.CHILD and 'os.pread(fd,4096,0)' in m.CHILD and 'JOB_SUBMIT' not in m.CHILD
assert 'p.kill(' not in m.TAIL and 'p.terminate(' not in m.TAIL
assert 'mon.drain();temps()' in m.TAIL and 'child '+str('') in m.TAIL
print(f'ACTUAL_MAINTENANCE_PREFIX_AND_GUARD_COMPOSITION_PASS; actual GPU core + synthetic UAPI header, {rejects} rejects, py_compile PASS; WSL/target NOT_RUN')

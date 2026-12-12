#!/usr/bin/env python3
"""Exact prior evidence replay and mock new bindings; never accesses a board."""
import ast, io, json, tempfile, types, zipfile
from pathlib import Path
from unittest.mock import patch
D=Path(__file__).resolve().parent; A=D/'ov_resume'
def load(p):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m
n=load(D/'e850-functional-preflight.py');ctl=load(D/'e850-validate-platform-resume.py');t=load(D/'e850-ov-transport-plan-single.py');p=load(A/'e850-prepare-ov-acceptance.py');i=t.load_integration();r=n.embedded('runtime',n.RUNTIME_SOURCE,n.RUNTIME_SHA);cold=n.embedded('cold',n.COLD_SOURCE,n.COLD_SHA);promote=load(A/'e850-promote-platform-default.py');base=load(A/'e850-platform-acceptance.py')
assert n.ident(Path(ctl.__file__).read_bytes())[1]==n.RECOVERED_SHA
m,prof,plan=p.staged((A/p.STAGE_ZIP).read_bytes(),(A/p.RELEASE).read_bytes());remaining,k=r.actual_stage((D/n.PRIOR).read_bytes());manifest={**m,**remaining};assert len(manifest)==19
with zipfile.ZipFile(A/'e850-platform-default-20261212-020352-ba4cf1.zip') as z:
    assert z.testzip() is None; ep=json.loads(z.read('environment-plan.json'));env=z.read('after-boot1-env.bin');uart=z.read('uart.log').decode(errors='replace')
new=ep['new'];saved=ep['old'];expected=prof['linux_args'].removesuffix(i.EXTRA)
assert n.ident(env)==[131072,n.ENV_SHA_VALUE] and i.verify_profile(prof,plan,new)==prof['uboot_args'] and cold.boot_evidence(uart,expected)
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]
with zipfile.ZipFile(A/'e850-autonomous-trial-20261212-014705-9c58b9.zip') as z:mf=json.loads(z.read('deployment-manifest.json'))
required=tuple(v['name'] for v in plan['modules'])+('e850_tmu_init_read',)
promote.LAST=cold.LAST;promote.KMSG_SHA=cold.KMSG_SHA
src=n.saved_guard(promote,base,expected,mf,required,manifest,prof,k,cold.BOOT);compile(src,'saved guard','exec');assert b'OV_SAVED_PREBOOT_GUARD_PASS' in src and b'Latest actual stage prefix differs' in src
boot='12345678-1234-1234-1234-123456789abc'
class Mock:
    STATE="synthetic native state command"
    def __init__(self):self.events=[]
    def common(self,a):return '# synthetic common'
    def ps_quote(self,v):return "'"+v.replace("'","''")+"'"
    def trial_args(self,s,mode):return new['bootargs']
    def wait_reboot(self,a,fd):self.events.append('wait_reboot');assert self.reboot_code(a).count('systemctl reboot`r')==1
    def uart_gate(self,a,fd,s):assert s==new;self.events.append('current_saved_gate')
    def send(self,fd,s):assert s=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000\r';self.events.append('booti')
    def read_uart(self,fd,timeout,until=None):self.events.append('receive');return uart if until is not None else ''
    def kernel_end(self,v,mode):return True
    def kernel_ok(self,v):self.events.append('kernel_ok')
    def powershell(self,code,timeout):assert 'Boot ID changed; no reboot' in code;self.events.append('orderly_reboot');return 0,'ORDERLY_REBOOT_REQUEST_SENT'
q=Mock();d=types.SimpleNamespace(PREFIX=expected.removesuffix(new['bootargs']))
for arg,bid in [(expected,cold.BOOT),(prof['linux_args'],boot)]:
    c=n.reboot_code(ctl,q,q,d,saved,arg,bid);assert c.count('systemctl reboot`r')==1 and 'Boot ID changed; no reboot' in c and bid.replace('-','\\-') in c
    assert c.index('Boot ID changed; no reboot')<c.index('systemctl reboot`r')
class Configure:
    def configure_loaded(self,a,fd,resume,prof,plan,newargs):
        assert newargs==new;q.events.append('configure');return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'
n.trial_boot(q,q,q,ctl,None,d,saved,new,None,Configure(),prof,plan,expected,cold.BOOT,None);assert q.events==['wait_reboot','current_saved_gate','configure','booti','receive','kernel_ok']
q.events=[];n.restore_boot(q,q,ctl,d,saved,expected,prof['linux_args'],boot,cold,None);assert q.events==['orderly_reboot','receive','receive']
s=n.restore_guard(r,manifest,prof,boot,Path('/tmp/e850-ov-trial-20261212-220000-abcdef'),k);compile(s,'restore guard','exec');assert b'OV_RESTORE_FINAL_GUARD_PASS' in s and b'auth.unlink()' not in s
# Actual recovered Python source plus dynamically compiled function fallback.
exec(compile('def sample():\n    return 1\n','<synthetic-generated-helper>','exec'),ns:={});f=ns['sample'];a=types.SimpleNamespace(command=f,read_uart=f,host_guard=f);b=types.SimpleNamespace(wait_reboot=f);m=types.SimpleNamespace(uart_gate=f,kernel_end=f,kernel_ok=f,query=f,state=f,helpers=f);de=types.SimpleNamespace(verify_state=f,verify_map=f,MAP_QUERY='command -v od');rp=types.SimpleNamespace(stage_runner=f);rt=types.SimpleNamespace(uart_preflight=f)
x=(None,rt,None,None,ctl,None,rp,m,None,de,a,b,None,None,None,None,None)
inv=n.source_inventory(x);assert inv['wait_reboot']['source'] is None and 'RETURN_' in inv['wait_reboot']['bytecode_disassembly'] and inv['uart_gate']['same_function_as']=='wait_reboot'
assert n.classify_elf('ELF64 AArch64 little endian','(NEEDED) Shared library: [libc.so]')['status']=='ANDROID_ABI_NOT_NATIVE_DEBIAN'
assert n.classify_elf('ELF64 AArch64 little endian','(NEEDED) Shared library: [libc.so.6]')['status']=='NATIVE_CANDIDATE_UNVERIFIED'
assert n.classify_elf('ELF64 x86-64 little endian','(NEEDED) Shared library: [libc.so.6]')['status']=='ABI_NOT_ESTABLISHED'
# Simulated read-only debugfs/ELF contract, no real vendor image in this environment.
with tempfile.TemporaryDirectory() as td:
    root=Path(td);img=root/'vendor.img';img.write_bytes(b'vendor fixture');out=root/'out';out.mkdir();n.VENDOR_REL=Path('vendor.img');n.VENDOR_SIZE=img.stat().st_size;n.VENDOR_SHA=n.digestfile(img)
    class Result:
        def __init__(self,s='',rc=0):self.stdout=s.encode();self.stderr=b'';self.returncode=rc
    def run(args,**kw):
        assert '-w' not in args
        if args[0]=='debugfs':
            c=args[2];assert args[1]=='-R' and args[3]==str(img)
            if c.startswith('stat '):
                if 'libGLES_mali.so' in c:return Result('Type: regular\nSize: 4\n')
                if 'libOpenCL.so' in c:return Result('Type: symlink\nSize: 4\n')
                return Result('File not found by ext2_lookup')
            if c.startswith('dump '):Path(c.split()[-1]).write_bytes(b'ELF!');return Result()
        if args[0]=='readelf':return Result('ELF64 AArch64 little endian' if args[1]=='-h' else '(NEEDED) Shared library: [libc.so]')
        raise AssertionError(args)
    with patch.object(Path,'home',return_value=root),patch.object(n.shutil,'which',side_effect=lambda x:x),patch.object(n.subprocess,'run',side_effect=run):n.gpu_vendor_review(out)
    data=json.loads((out/'gpu-vendor-abi.json').read_text());assert data['candidates']['/lib64/egl/libGLES_mali.so']['status']=='ANDROID_ABI_NOT_NATIVE_DEBIAN' and '/lib64/libOpenCL.so' in data['skipped'] and len(data['absent'])==4
print('ACTUAL_SAVED_ENV_AND_19_STAGED_FILE_PROFILE_REPLAY_PASS; actual prior UART automatic boot evidence PASS')
print('SYNTHETIC_REBOOT_CODE_NATIVE_GUARD_TRIAL_RESTORE_BINDING_PASS; dynamic source fallback PASS; GPU read-only tool mock PASS')

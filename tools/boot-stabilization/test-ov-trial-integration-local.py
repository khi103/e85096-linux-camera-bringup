import importlib.util, io, json, re, zipfile, shlex
from pathlib import Path
D=Path('/mnt/data')
def load(path):
    spec=importlib.util.spec_from_file_location(path.stem,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
x=load(D/'e850-ov-trial-integration.py');r=load(D/'ov-boot-helpers/e850-resume-camera-uboot.py');p=load(D/'e850-prepare-ov-acceptance.py')
assert x.read_log((D/'e850-ov-acceptance-_31n2nqw.log').read_bytes())==x.PAYLOAD_ID
mf,prof,plan=p.staged((D/p.STAGE_ZIP).read_bytes(),(D/p.RELEASE).read_bytes())
with zipfile.ZipFile(D/'core-reference/e850-platform-default-20261212-020352-ba4cf1.zip') as z:saved=json.loads(z.read('environment-plan.json'))['new'];assert x.ident(z.read('after-boot1-env.bin'))[1]==x.ENV_SHA
assert x.verify_profile(prof,plan,saved)==prof['uboot_args']
class Mock:
    def __init__(self):self.env=dict(saved);self.calls=[];self.crcs=[]
    def command(self,fd,cmd,timeout=30):
        assert len(cmd.encode('ascii'))<=150;self.calls.append(cmd)
        if cmd.startswith('ext4load '):return str(next(f[2] for f in x.BOOT_FILES if cmd.endswith(f[0])))+' bytes read'
        if cmd.startswith('crc32 '):return cmd
        if cmd.startswith('setenv '):
            parts=shlex.split(cmd);k=parts[1]
            if len(parts)==2:self.env.pop(k,None)
            else:self.env[k]=re.sub(r'\$\{([^}]+)\}',lambda m:self.env[m[1]],parts[2])
            return ''
        if cmd.startswith('printenv '):return cmd.split()[1]+'='+self.env[cmd.split()[1]]
        if cmd.startswith('if test '):
            a,b=re.match(r'if test "\$\{([^}]+)\}" = "([^"]*)";',cmd).groups();v=re.sub(r'\$\{([^}]+)\}',lambda m:self.env[m[1]],b);assert self.env[a]==v
            return re.search('then echo (\\w+);',cmd)[1]
        if cmd.startswith('if run e850_fdt;'):return 'E850_FDT_PASS'
        if cmd.startswith('if fdt get value '):self.env[cmd.split()[4]]=self.env['bootargs'];return 'FA_OK'
        if cmd.startswith('fdt print /cpus/cpu@'):
            i=int(re.search('cpu@(\\d+)',cmd)[1]);return f'reg = <0x00000000 0x{(i if i<4 else 256+i-4):08x}>'
        if cmd=='fdt header':return 'header'
        raise RuntimeError(cmd)
    def read_env_value(self,t,k):return t.removeprefix(k+'=')
    def check_crc(self,t,a,n,c):assert (a,n,c) in [f[1:] for f in x.BOOT_FILES];self.crcs.append(c)
    def verify_header(self,t):assert t=='header'
    def note(self,t):pass
old=Mock();orig=r.ARGS
try:
    r.ARGS=prof['uboot_args'];r.configure_args(old,0,r.ARGS)
except RuntimeError as ex:assert str(ex)=='New U-Boot command exceeds bound'
else:raise AssertionError('Previous extended-args regression not reproduced')
finally:r.ARGS=orig
m=Mock();assert x.configure_loaded(m,0,r,prof,plan,saved)=='booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000';assert m.env==dict(saved,bootargs=prof['uboot_args']);assert len(m.crcs)==3 and r.ARGS==saved['bootargs'];assert not any(re.search(r'^(booti|reset|saveenv|reboot)',v) for v in m.calls)
with zipfile.ZipFile(D/'ov-trial-replay/e850-integrated-trial-20261212-004659-ddd6ba.zip') as z,zipfile.ZipFile(io.BytesIO(z.read('target-result.zip'))) as t:cycles=[(json.loads(t.read(f'cycle{i}.json')),t.read(f'cycle{i}-sample.raw')) for i in range(2)]
assert x.verify_cycles(cycles)
rejects=0
for fn in [lambda:x.read_log(b'bad'),lambda:x.verify_profile(dict(prof,uboot_args='wrong'),plan,saved),lambda:x.verify_profile(prof,dict(plan,bootargs='wrong'),saved),lambda:x.verify_cycles(cycles[:1]),lambda:x.verify_cycles([cycles[0],cycles[0]]),lambda:x.verify_cycle(cycles[0][0],b'bad'),lambda:x.verify_cycle(dict(cycles[0][0],rc=1),cycles[0][1])]:
    try:fn()
    except RuntimeError:rejects+=1
    else:raise AssertionError('negative accepted')
print('ACTUAL_LOG_PROFILE_PRIOR_RAW_AND_MOCK_UBOOT_PASS',len(m.calls),'commands',rejects,'rejects; NO_TARGET_IO')

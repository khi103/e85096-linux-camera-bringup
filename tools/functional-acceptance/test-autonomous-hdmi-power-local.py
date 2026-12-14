#!/usr/bin/env python3
"""Local-only actual archive/source replay and mocked filesystem/control tests.
No board, UART, Windows, real systemd or I2C operations.
"""
import contextlib,gzip,importlib.util,io,json,os,pathlib,re,shutil,tempfile,types,zipfile
P=pathlib.Path('/mnt/data');H=P/'hdmi-prepare';I=P/'final-inputs'
def load(p):
    s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def reject(fn):
    try:fn()
    except (RuntimeError,AssertionError,FileNotFoundError):return
    raise AssertionError('negative fixture accepted')
def zopen(p,h):
    assert m.sha(p.read_bytes())==h;z=zipfile.ZipFile(p);assert z.testzip() is None;return z
m=load(P/'e850-autonomous-hdmi-power.py');b=load(P/m.BRIDGE);off=load(P/m.OFFLINE);h=off.old();f=load(H/'e850-functional-preflight.py');pr=load(H/'e850-promote-platform-default.py');base=load(H/'e850-platform-acceptance.py');ins=load(H/'e850-install-autonomous-trial.py');ctl=load(I/'e850-validate-platform-resume.py');cold=load(I/'e850-cold-platform.py')
z=zopen(P/h.PRIOR,h.PRIOR_SHA);expected=json.loads(z.read('restored-boot.json'))['args'];k0=h.previous((P/h.PRIOR).read_bytes(),expected);k1=b.latest(k0,(P/b.PRIOR).read_bytes());k=m.prior((P/m.PRIOR).read_bytes(),k1,b,off);ops=b.parse_reference((P/b.REF).read_bytes())
reject(lambda:m.prior((P/m.PRIOR).read_bytes()+b'x',k1,b,off));reject(lambda:m.prior((P/m.PRIOR).read_bytes(),b'wrong',b,off))
aut=zopen(next(I.glob('*autonomous-trial*.zip')),'e0827ec22227fc1137d1a29ea94f2cd7512d9af6ad091172290baf84eb1439cd');mf=json.loads(aut.read('deployment-manifest.json'))
with zipfile.ZipFile(io.BytesIO(z.read('restored-service.zip'))) as x:order=re.findall(r'(?m)^MODULE_LOAD_PASS (\S+)\s*$',x.read('e850-platform-startup.log').decode());required=tuple(order[1:]+order[:1]);assert order[0]=='e850_tmu_init_read'
assert len(required)==22
ov=zopen(next(I.glob('*stage-ov-trial*.zip')),'fafe8858b8f61f5de82f3a6f2d20506a9b1350f0abf4d787b5e7706357badc0d')
# The stage OV hash is checked by the full retained WSL context; local fixture
# here uses exact file bytes and checks all 19 readback entries against archives.
assert ov.testzip() is None
rem=zopen(next(I.glob('*stage-remaining*.zip')),'87da347153115805a85018892ca3b8f399b2993b77b3889bd41d88198d5536f2');manifest=json.loads(ov.read('staged-manifest.json'));other=json.loads(rem.read('staged-manifest.json'));assert len(manifest)==7 and len(other)==12 and not set(manifest)&set(other);manifest.update(other)
release=zopen(next((P/'uart-hdmi-inputs').glob('*release-inputs*.zip')),'64e9d42c05d612e4b7919615b500646d17bd30deabc92557a896c147e5ec79b4');prof=json.loads(release.read('trial-profiles/profiles/ov5647/boot-profile.json'))
args=(b,h,pr,base,expected,mf,required,manifest,prof,ops);a=m.startup_source(*args);pr.LAST=17;pr.KMSG_SHA='changed';assert a==m.startup_source(*args)
files={'startup.py':a,m.UNIT:m.UNIT_TEXT,'authorized':m.AUTH};texts=[a]
for mode in (True,False):
    c=m.current_source(b,h,f,pr,ins,base,expected,mf,required,manifest,prof,k,ops,files,mode);texts.append(c);assert len(gzip.compress(c,mtime=0))<65536
    assert c.count(b'new_install(mon)')==(2 if mode else 1) and c.count(b'HDMI_AUTONOMOUS_CURRENT_GUARD_PASS')==1
    assert c.index(b'backup();need')<c.index(b'    state();mon.drain();'+(b'new_install(mon)' if mode else b'verify_new()'))
newboot='00000000-0000-4000-8000-000000000001';pc=m.post_source(h,pr,ins,base,expected,mf,required,manifest,prof,newboot,files);texts.append(pc)
for s in texts:compile(s,'generated','exec');assert len(gzip.compress(s,mtime=0))<65536
assert b'pattern_io' not in a and b'def display(' not in a and b'mmap.mmap(' not in a
assert b'After=local-fs.target e850-platform.service' in m.UNIT_TEXT and b'ConditionKernelCommandLine=!e850.residual_trial' in m.UNIT_TEXT and b'Restart=no' in m.UNIT_TEXT and b'TimeoutStartSec=infinity' in m.UNIT_TEXT
assert b'program_bridge(mon)' in a and b'BOOT=read(' in a and b'fresh_anchor();mon=Monitor();mon.drain()' in a
assert b'USB_STATE=CONFIGURED' not in m.detached_boot_evidence.__code__.co_consts
# Actual previous initramfs source confirms storage boot is not host-dependent.
bootcore=zopen(next((P/'uart-hdmi-inputs').glob('*boot-core*.zip')),'0f52a8649dd2c934ef6838664b61d21ad52da2810542f44b71f102722857c16d')
assert bootcore.testzip() is None
s=bootcore.read('boot/initramfs-text/bin/stage1-storage');u=bootcore.read('boot/initramfs-text/bin/stage1-usb');assert b'/bin/stage1-usb --setup-only' in s and b'exec "$BB" switch_root' in s and b'ACM setup complete; no host wait' in u
# Actual UART replay. This is the recorded old USB-connected boot with only
# the USB marker removed as a negative/positive parser fixture, NOT new boot.
uart=z.read('restore-uart.log').decode(errors='replace').replace('\x00','');assert cold.boot_evidence(uart,expected);assert m.detached_boot_evidence(uart,expected,base.REL);assert m.detached_boot_evidence(uart.replace('USB_STATE=CONFIGURED',''),expected,base.REL)
for v in (uart.replace('Handing PID1 to /sbin/init (systemd)','missing'),uart.replace('46926148 bytes read in ','0 bytes read in '),uart+'\nKernel panic\n',uart+'\n=> \n',uart.replace('Kernel command line: '+expected,'Kernel command line: '+expected+' x')):assert not m.detached_boot_evidence(v,expected,base.REL)
plan=json.loads(zipfile.ZipFile(next(I.glob('*platform-default*.zip'))).read('environment-plan.json'));orig=plan['new']['bootargs'];prefix=expected[:-len(orig)];M=types.SimpleNamespace(common=lambda a:'# fixture',STATE='STATE',ps_quote=lambda s:"'"+s.replace("'","''")+"'",trial_args=lambda saved,mode:orig);D=types.SimpleNamespace(PREFIX=prefix);ps=m.poweroff_code(f,ctl,M,None,D,plan['old'],expected);assert ps.count('systemctl poweroff`r')==1 and 'systemctl reboot`r' not in ps and 'ORDERLY_POWEROFF_REQUEST_SENT' in ps and re.escape(m.BOOT) in ps
# RTC uses independent elapsed-time bounds; cannot claim full power isolation.
before={'host_monotonic_bounds':[1,2],'rtc':{'name':'s2mpu12-rtc','since_epoch':'1000'}};after={'host_monotonic_bounds':[121,122],'rtc':{'name':'s2mpu12-rtc','since_epoch':'1120'}};assert m.rtc_compare(before,after,60)['status']=='ELAPSED_TIME_CONSISTENT'
for bad,secs in [({'host_monotonic_bounds':[121,122],'rtc':{'name':'s2mpu12-rtc','since_epoch':'1000'}},60),(after,59),({'host_monotonic_bounds':[121,122],'rtc':{'name':'other','since_epoch':'1120'}},60)]:assert m.rtc_compare(before,bad,secs)['status']=='NOT_ESTABLISHED'
# Real temporary filesystem installation using exact extracted put/syncdir;
# mock systemd and bridge preflight. No real persistent host files are touched.
for mode in ('good','existing','preflight','verify','enable'):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td);path=lambda p:root/str(p).lstrip('/')
        for n in ('/opt','/etc/systemd/system/multi-user.target.wants','/run/systemd/system','/usr/lib/systemd/system','/lib/systemd/system'):path(n).mkdir(parents=True,exist_ok=True)
        calls=[];dest=path(m.DEST);unit=path('/etc/systemd/system')/m.UNIT;link=unit.parent/'multi-user.target.wants'/m.UNIT
        def check_env():calls.append('env')
        def bridge(mon):
            calls.append('preflight')
            if mode=='preflight':raise RuntimeError('mock preflight failure')
        def command(argv,timeout):
            calls.append(argv)
            if mode=='verify' and argv[0]=='systemd-analyze':raise RuntimeError('verify failure')
            if argv[:2]==['systemctl','enable']:
                assert (dest/'startup.py').read_bytes()==a and (dest/'authorized').read_bytes()==m.AUTH
                if mode=='enable':raise RuntimeError('mock enable failure')
                link.symlink_to(unit)
            if argv[:2]==['systemctl','show']:return 'inactive\n'
            return ''
        ns=dict(P=path,DEST=m.DEST,UNIT=m.UNIT,FILES=files,os=os,shutil=shutil,hashlib=m.hashlib,need=m.need,ident=lambda p:m.ident(p.read_bytes()),state=lambda:None,check_env=check_env,bridge_preflight=bridge)
        exec(m.install_helpers(ins),ns);exec(m.INSTALL,ns);ns['command']=command
        if mode=='existing':dest.mkdir()
        try:
            with contextlib.redirect_stdout(io.StringIO()):ns['new_install'](types.SimpleNamespace(drain=lambda:None))
            assert mode=='good';assert link.is_symlink();ns['verify_new']();reject(lambda:ns['new_install'](types.SimpleNamespace(drain=lambda:None)))
        except RuntimeError:
            assert mode!='good';assert not link.is_symlink()
            if mode in ('existing','preflight'):assert not unit.exists()
            if mode=='verify':assert not (dest/'authorized').exists()
        assert not any(isinstance(x,list) and x[:2]==['systemctl','start'] for x in calls)
# Actual generated startup tail with mocked guard and bridge, no I2C calls.
tail=a.decode().split('\nrc=1;mon=None\ntry:\n',1)[1];tail='rc=1;mon=None\ntry:\n'+tail
for mode in ('good','bad_auth','bad_state','bad_bridge'):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td);path=lambda p:root/str(p).lstrip('/');stage=path(m.RUNDIR);stage.mkdir(parents=True);auth=path(m.DEST)/'authorized';auth.parent.mkdir(parents=True);auth.write_bytes(m.AUTH if mode!='bad_auth' else b'wrong');calls=[]
        def state():
            calls.append('state')
            if mode=='bad_state':raise RuntimeError('bad state')
        def program(mon):
            calls.append('bridge')
            if mode=='bad_bridge':raise RuntimeError('bad bridge')
            return {'writes':115,'hpd_after':False}
        ns=dict(STAGE=stage,P=path,AUTH=m.AUTH,sys=types.SimpleNamespace(argv=['startup.py'],exit=lambda rc:(_ for _ in ()).throw(SystemExit(rc))),need=m.need,read=lambda p:newboot,re=re,state=state,check_env=lambda:None,check_staged=lambda:None,fresh_anchor=lambda:None,Monitor=lambda:types.SimpleNamespace(drain=lambda:None,close=lambda:calls.append('close')),inventory=lambda:{},program_bridge=program,json=json,temps=lambda:{})
        try:
            with contextlib.redirect_stdout(io.StringIO()):exec(tail,ns)
        except SystemExit as e:assert e.code==(0 if mode=='good' else 1)
        assert (stage/'result.json').exists()==(mode=='good');assert calls.count('bridge')==(1 if mode in ('good','bad_bridge') else 0)
print('PASS actual prior archive / 19 staged identities / actual initramfs no-host-wait / exact UART replay; generated startup/current/post compile & deterministic bytes; mock install and startup failures, detached UART negatives, RTC comparisons. Real WSL, systemd, board and physical POWER NOT_RUN.')
print('generated raw / gzip bytes',[(len(s),len(gzip.compress(s,mtime=0))) for s in texts])

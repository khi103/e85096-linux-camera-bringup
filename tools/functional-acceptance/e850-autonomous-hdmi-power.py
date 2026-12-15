#!/usr/bin/env python3
"""Install only a separate, guarded HDMI startup service; one optional approved
physical POWER trial of the unchanged saved OV/CPU8 profile, no USB host boot
commands, no saveenv/flash/module changes. Not full-platform acceptance.
Uses the retained verified controller chain and private reference, not copied
vendor register tables. All new persistent files only, no overwrite/retry.
"""
import base64,hashlib,io,json,os,re,shlex,subprocess,sys,time,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); PREFIX='e850-autonomous-hdmi-power-'
BRIDGE='e850-hdmi-bridge.py'; BRIDGE_SHA='d4b616abbd7d283bdf88f9f35c3e99074cfed6d9fad32ed4cf86e94b993c5024'
OFFLINE='e850-hdmi-offline.py'; OFFLINE_SHA='1054b5dce09918921f5c2cc3cc4ef9bfa288164cb673b63eae80ddaa88bff94a'
PRIOR='e850-hdmi-bridge-20261214-114913-97f9fd.zip'; PRIOR_SHA='b376213d0cf50e24fa80289448b7573ee79028bf5ebe21132d2971ba83020c05'
BOOT='0f17b843-7f51-4f84-aedb-c75ae26c0988'; KMSG_SHA='b2fd1822c3f03f0b47c536a36b86a29c10f39bf9b507a31efe56a253ebbb8dd4'
ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
UNIT='e850-hdmi-init.service'; DEST='/opt/e850-hdmi-init'; RUNDIR='/run/e850-hdmi-init'; AUTH=b'E850-HDMI-AUTONOMOUS-APPROVED\n'
UNIT_TEXT=b'''[Unit]
Description=E850-96 guarded LT8912B display startup
Requires=e850-platform.service
After=local-fs.target e850-platform.service e850-wifi.service
ConditionKernelCommandLine=maxcpus=8
ConditionKernelCommandLine=e850.core_test=1
ConditionKernelCommandLine=!e850.residual_trial
ConditionPathExists=/opt/e850-hdmi-init/authorized

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -I /opt/e850-hdmi-init/startup.py
RemainAfterExit=yes
Restart=no
TimeoutStartSec=infinity
RuntimeDirectory=e850-hdmi-init
RuntimeDirectoryMode=0700
RuntimeDirectoryPreserve=yes
StandardOutput=append:/run/e850-hdmi-init.log
StandardError=inherit

[Install]
WantedBy=multi-user.target
'''

def need(v,msg):
    if not v:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(b):return [len(b),sha(b)]
def note(s):print(s,flush=True)
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'SHA differs '+str(p));return b
def load(n,h):
    p=P/n;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h,65536),str(p),'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Exact source anchor differs '+a[:90]);return s.replace(a,b,1)
def jsonwrite(p,obj):
    with p.open('x') as f:json.dump(obj,f,indent=2,sort_keys=True);f.write('\n')
def prior(raw,prefix,b,off):
    need(ident(raw)==[141999,PRIOR_SHA],'Prior HDMI ZIP identity')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names={'boot1-env.bin','kernel.kmsg','operator-observation.json','session.log','unit-status.txt','worker-plan.json','worker.log'}
        need(len(z.namelist())==len(names) and set(z.namelist())==names and z.testzip() is None,'Prior HDMI ZIP CRC/inventory')
        need(json.loads(z.read('operator-observation.json'))=={'operator_observation':'RGB'},'Prior physical display evidence missing')
        need(json.loads(z.read('worker-plan.json'))['boot']==BOOT,'Prior boot differs')
        need(off.status(z.read('unit-status.txt').decode())=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'},'Prior worker failed')
        rows=re.findall(r'(?m)^HDMI_RESULT (.+)$',z.read('worker.log').decode());need(len(rows)==1,'Prior bridge result absent');r=json.loads(rows[0]);b.verify_bridge(r)
        need(r['memory_readback']=='PASS' and r['original_sha256']!=r['restored_sha256'] and 'STOP: Framebuffer restore proof missing;' in z.read('session.log').decode(),'Prior R38 STOP evidence differs')
        env=z.read('boot1-env.bin');k=z.read('kernel.kmsg')
    need(ident(env)==[131072,ENV_SHA] and ident(k)==[147140,KMSG_SHA] and k.startswith(prefix),'Prior env/kmsg differs')
    need([int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]==list(range(1837)),'Prior log sequence differs')
    return k

def context():
    b=load(BRIDGE,BRIDGE_SHA);off=load(OFFLINE,OFFLINE_SHA);h=off.old();ov=h.load(P/h.OV,h.OV_SHA);f,ctx=ov.context();z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    prefix=h.previous(h.checked(P/h.PRIOR,h.PRIOR_SHA,4*1024*1024),expected)
    old=b.latest(prefix,b.checked(P/b.PRIOR,b.PRIOR_SHA,138860));k=prior(checked(P/PRIOR,PRIOR_SHA,1024*1024),old,b,off)
    ops=b.parse_reference(b.checked(P/b.REF,b.REF_SHA,3538));need(ident(env)==[131072,ENV_SHA] and h.BOOT==BOOT and len(manifest)==19,'Context mismatch')
    # Reuse exact native framebuffer source review, not a new driver assumption.
    live=h.load(P/h.LIVE,h.LIVE_SHA);src=(live.BASE/'vendor-src').resolve(strict=True)
    live.fb_source(live.checked(src/live.DPU/'decon_core.c',live.FB_CORE_SHA),live.checked(src/live.DPU/'decon_dsi.c',live.FB_DSI_SHA),live.checked(live.BASE/'build/.config',live.CFG_SHA))
    return b,off,h,ov,f,ctx,k,ops

def decl(**kw):return ''.join(n+'='+repr(v)+'\n' for n,v in kw.items())
def prefix_source(promote,base,expected,mf,required,boot):
    s=promote.guard_source(base,expected,mf,required,boot,False).decode();anchor='\nstate()\nif AFTER:';need(s.count(anchor)==1,'Native guard boundary differs');return s.split(anchor,1)[0]+'\n'
def staged_source(manifest,prof):
    return decl(STAGED=manifest,BOOT_FILES=prof['boot_files'],ENV_SHA=ENV_SHA)+r'''
def check_staged():
    for p,v in STAGED.items():need(P(p).resolve(strict=True)==P(p) and ident(p)==v,'Staged identity differs '+p)
    for f in BOOT_FILES:need(ident(f['target_path'])==[f['bytes'],f['sha256']],'Shared boot file differs')
    for p in ('/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):
        need(not os.path.lexists(p),'Unexpected trial authorization/unit')
def check_env():
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','Boot1 RO differs')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(hashlib.sha256(f.read(131072)).hexdigest()==ENV_SHA,'Saved env differs')
'''

def geometry_source(h):
    needle='\ndef pattern_io(';need(h.DISPLAY.count(needle)==1,'Framebuffer source boundary');return h.DISPLAY.split(needle,1)[0]+'\n'

INVENTORY=r'''
def inventory():
    # New boot, before ACM reconnect. Read-only enumeration; no RF or USB role
    # changes, no packet generation or firmware loads. Not a functional PASS.
    def opt(p):
        try:return read(p)
        except OSError:return None
    usb=[]
    for p in sorted(P('/sys/bus/usb/devices').glob('*')):
        if (p/'idVendor').is_file() and (p/'idProduct').is_file():
            usb.append({'node':p.name,**{n:opt(p/n) for n in ('idVendor','idProduct','bDeviceClass','speed','product')}})
    nets=[{'name':p.name,'operstate':opt(p/'operstate'),'carrier':opt(p/'carrier')} for p in sorted(P('/sys/class/net').glob('*'))]
    udcs=[{'name':p.name,'state':opt(p/'state')} for p in sorted(P('/sys/class/udc').glob('*'))]
    bt=[p.name for p in sorted(P('/sys/class/bluetooth').glob('hci*'))]
    rtc={n:opt(P('/sys/class/rtc/rtc0')/n) for n in ('name','since_epoch','hctosys','date','time')}
    return {'usb':usb,'network':nets,'udc':udcs,'bluetooth':bt,'rtc':rtc,'npu_candidate_300c_5801':any(x['idVendor']=='300c' and x['idProduct']=='5801' for x in usb),'scope':'enumeration_only'}
'''
FRESH=r'''
def fresh_anchor():
    global LAST,KMSG_SHA
    k=P('/run/e850-platform-startup.kmsg').read_bytes();rows=split(k);need(rows and rows[0][0]==0,'Fresh core log missing')
    for n,b in rows:
        msg=b.split(b';',1)[1].split(b'\n',1)[0].decode(errors='replace');need(not(re.search(FAULT,msg,re.I) and not re.search(BENIGN,msg)),'Fresh startup fault seq '+str(n))
    LAST=rows[-1][0];KMSG_SHA=hashlib.sha256(k).hexdigest();return k
'''

THERMAL_READY=r'''
def bridge_ready(mon):
    # Check readiness only before the first access. Never retry a transaction.
    deadline=time.monotonic()+30
    stable=0
    checked_at=None
    while time.monotonic()<deadline:
        mon.drain()
        sample=temps()  # existing mode, coverage, 10 C and 5..54 C guards
        stable=stable+1 if max(sample.values())<=44000 else 0
        print('HDMI_TEMPERATURE',round(time.monotonic(),3),sample,stable,flush=True)
        if stable>=5:
            if checked_at is None or time.monotonic()-checked_at>6:
                state()
                checked_at=time.monotonic()
            check_env()
            mon.drain()
            final=temps()
            now=time.monotonic()
            print('HDMI_BEFORE_IO',round(now,3),final,flush=True)
            need(now<deadline,'HDMI preparation timeout')
            if max(final.values())<=44000 and now-checked_at<=6:
                return
            # No I2C access yet. A warm but valid sample breaks the streak.
            stable=0
        time.sleep(1)
    raise RuntimeError('HDMI temperature did not settle before first access')
'''

def with_bridge_ready(source):
    need('def bridge_ready(' not in source,'HDMI readiness already present')
    source=once(source,'\nrc=1;mon=None\n',THERMAL_READY+'\nrc=1;mon=None\n')
    source=once(source,'    inv=inventory();r=program_bridge(mon);',
                '    inv=inventory();bridge_ready(mon);r=program_bridge(mon);')
    compile(source,'HDMI thermal readiness','exec')
    return source.encode()

def startup_source(b,h,promote,base,expected,mf,required,manifest,prof,ops):
    # Make generated boot bytes deterministic in parent, child and post phases.
    promote.LAST=h.LAST;promote.KMSG_SHA=h.START_SHA
    s=prefix_source(promote,base,expected,mf,required,BOOT)
    s=once(s,'STAGE=P(__file__).resolve().parent;',"STAGE=P('/run/e850-hdmi-init');")
    # Startup does not depend on unrelated staged camera/peripheral files.
    s+=decl(ENV_SHA=ENV_SHA)+"\ndef check_env():\n    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','Boot1 RO differs')\n    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(hashlib.sha256(f.read(131072)).hexdigest()==ENV_SHA,'Saved env differs')\n"+geometry_source(h)+b.bridge_source(ops)+INVENTORY+FRESH+decl(AUTH=AUTH)
    s+=r'''
rc=1;mon=None
try:
    need(not sys.argv[1:] and STAGE.is_dir() and STAGE.resolve(strict=True)==STAGE,'Wrong startup invocation')
    need(P('/opt/e850-hdmi-init/authorized').is_file() and not P('/opt/e850-hdmi-init/authorized').is_symlink() and P('/opt/e850-hdmi-init/authorized').read_bytes()==AUTH,'Missing authorization')
    BOOT=read('/proc/sys/kernel/random/boot_id');need(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',BOOT),'Bad boot id')
    state();check_env();fresh_anchor();mon=Monitor();mon.drain()
    # One initialization on this new boot, after the existing core service.
    inv=inventory();r=program_bridge(mon);state();check_env();mon.drain()
    with (STAGE/'result.json').open('x') as f:json.dump({'boot':BOOT,'bridge':r,'pre_bridge_inventory':inv,'temperatures':temps(),'scope':'bridge_programmed_not_physical_observation'},f,sort_keys=True);f.write('\n')
    print('AUTONOMOUS_HDMI_INIT_PASS; physical monitor observation separate',flush=True);rc=0
except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True)
finally:
    if mon:mon.close()
sys.exit(rc)
'''
    return with_bridge_ready(s)

INSTALL=r'''
def verify_new(active=False):
    dest=P(DEST);unit=P('/etc/systemd/system')/UNIT;link=unit.parent/'multi-user.target.wants'/UNIT
    need(dest.is_dir() and dest.resolve(strict=True)==dest and set(x.name for x in dest.iterdir())=={'startup.py','authorized'},'New service directory differs')
    for p,v in ((dest/'startup.py',FILES['startup.py']),(dest/'authorized',FILES['authorized']),(unit,FILES[UNIT])):need(ident(p)==[len(v),hashlib.sha256(v).hexdigest()] and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'New file identity differs '+str(p))
    need(link.is_symlink() and link.resolve(strict=True)==unit,'HDMI enable link differs')
    need(not any(os.path.lexists(P(root)/(UNIT+'.d')) for root in ('/etc/systemd/system','/run/systemd/system','/usr/lib/systemd/system','/lib/systemd/system')),'HDMI unit drop-in exists')
    if not active:need(command(['systemctl','show','-p','ActiveState','--value',UNIT],10).strip()=='inactive','HDMI service unexpectedly active')
def new_install(mon):
    dest=P(DEST);unit=P('/etc/systemd/system')/UNIT;link=unit.parent/'multi-user.target.wants'/UNIT
    for p in (dest,unit,link):need(absent(p),'Existing HDMI deployment; no overwrite '+str(p))
    for root in ('/etc/systemd/system','/run/systemd/system','/usr/lib/systemd/system','/lib/systemd/system'):
        need(absent(P(root)/(UNIT+'.d')),'Existing HDMI override')
        if root!='/etc/systemd/system':need(absent(P(root)/UNIT),'Existing HDMI unit')
    for p in (dest.parent,unit.parent,link.parent):need(p.is_dir() and p.resolve(strict=True)==p and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'Unsafe destination parent '+str(p))
    need(shutil.disk_usage(dest.parent).free>32*1024*1024,'Insufficient space')
    # Read-only preflight, not another bridge programming or RGB test.
    bridge_preflight(mon);state();mon.drain();check_env()
    dest.mkdir(mode=0o755);put(dest/'startup.py',FILES['startup.py'],0o644);put(unit,FILES[UNIT],0o644)
    compile((dest/'startup.py').read_bytes(),str(dest/'startup.py'),'exec');syncdir(dest);syncdir(dest.parent);syncdir(unit.parent)
    command(['systemd-analyze','verify',str(unit)],30);state();mon.drain()
    put(dest/'authorized',FILES['authorized'],0o600);syncdir(dest)
    command(['systemctl','enable',UNIT],30);verify_new();syncdir(link.parent);check_env();state();mon.drain()
    print('HDMI_NEW_SERVICE_INSTALLED_NOT_STARTED',flush=True)
'''

def install_helpers(ins):
    s=ins.INSTALL;need(s.count('def absent(p):')==1 and s.count('def run_install(mon):')==1,'Old installer helper boundary');return 'def absent(p):'+s.split('def absent(p):',1)[1].split('def run_install(mon):',1)[0]

def current_source(b,h,f,promote,ins,base,expected,mf,required,manifest,prof,k,ops,files,install):
    promote.LAST=h.LAST;promote.KMSG_SHA=h.START_SHA
    s=f.saved_guard(promote,base,expected,mf,required,manifest,prof,k,BOOT).decode()
    # The old guard already verifies exact current core and 19 staged identities,
    # immutable boot env, continuous log and actual idle/temperature conditions.
    extra=geometry_source(h)+b.bridge_source(ops)+decl(FILES=files,UNIT=UNIT,DEST=DEST)+install_helpers(ins)+INSTALL
    # check_env is available separately from the existing env readback.
    extra+=r'''
def check_env():
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','Boot1 RO differs')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(hashlib.sha256(f.read(131072)).hexdigest()==ENV_SHA,'Saved environment differs')
'''
    s=once(s,'\nstate();mon=Monitor()','\n'+extra+'\nstate();mon=Monitor()')
    s=once(s,"    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)","    state();mon.drain();"+('new_install(mon)' if install else 'verify_new()')+";check_env();state();mon.drain();print('HDMI_AUTONOMOUS_CURRENT_GUARD_PASS',flush=True)")
    compile(s,'HDMI autonomous current guard','exec');return s.encode()

def boot_files(b,h,ctx,ops):
    z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    return {'startup.py':startup_source(b,h,promote,base,expected,mf,required,manifest,prof,ops),UNIT:UNIT_TEXT,'authorized':AUTH}

def current_phase(c,result,install):
    b,off,h,ov,f,ctx,k,ops=c;z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x;q=lambda cmd,timeout=45:m.query(a,cmd,timeout)
    files=boot_files(b,h,ctx,ops);code=current_source(b,h,f,promote,ins,base,expected,mf,required,manifest,prof,k,ops,files,install);stage='/run/'+result.name+('-install' if install else '-prepower')
    out=ins.run_code(e,q,r15,stage,code,timeout=180);ins.assert_rc(out,'HDMI_AUTONOMOUS_CURRENT_GUARD_PASS');need(not install or 'HDMI_NEW_SERVICE_INSTALLED_NOT_STARTED' in out,'Install marker absent')
    wanted={n:ident(v) for n,v in files.items()}
    if install:jsonwrite(result/'installed-plan.json',wanted)
    else:need(json.loads((result/'installed-plan.json').read_text())==wanted,'Parent/child installed plan differs')
    note('HDMI new service installed, not started' if install else 'HDMI installed identity and current state verified');return files

RTC_CODE="import json,time,pathlib; p=pathlib.Path('/sys/class/rtc/rtc0'); d={n:(p/n).read_text().strip() if (p/n).is_file() else None for n in ('since_epoch','name','hctosys','date','time')}; print('RTC_SAMPLE '+json.dumps(d,sort_keys=True))"
def rtc_sample(q):
    lo=time.monotonic();out=q('python3 -I -c '+shlex.quote(RTC_CODE),30);hi=time.monotonic();rows=re.findall(r'(?m)^RTC_SAMPLE (.+)\s*$',out)
    need(len(rows)==1,'RTC sample response absent');d=json.loads(rows[0]);need(set(d)=={'since_epoch','name','hctosys','date','time'},'RTC sample fields differ');return {'host_monotonic_bounds':[lo,hi],'rtc':d}
def rtc_compare(before,after,off_seconds):
    b=before['rtc'];a=after['rtc'];lo=after['host_monotonic_bounds'][0]-before['host_monotonic_bounds'][1];hi=after['host_monotonic_bounds'][1]-before['host_monotonic_bounds'][0];result={'before':before,'after':after,'confirmed_off_seconds':off_seconds,'host_elapsed_bounds':[lo,hi],'scope':'DC supplied soft-off, USB detached; not full isolation or proof against firmware clock writes','status':'NOT_ESTABLISHED'}
    if not (b['name'] and b['name']==a['name'] and re.fullmatch(r'\d+',str(b['since_epoch'])) and re.fullmatch(r'\d+',str(a['since_epoch']))):return result
    delta=int(a['since_epoch'])-int(b['since_epoch']);result['rtc_elapsed_seconds']=delta
    if off_seconds>=60 and delta>0 and lo-3<=delta<=hi+3:result['status']='ELAPSED_TIME_CONSISTENT'
    return result

def poweroff_code(f,ctl,m,a,default,saved,expected):
    s=f.reboot_code(ctl,m,a,default,saved,expected,BOOT);s=once(s,'$p.Write("sync && systemctl reboot`r")','$p.Write("sync && systemctl poweroff`r")');return once(s,'ORDERLY_REBOOT_REQUEST_SENT','ORDERLY_POWEROFF_REQUEST_SENT')
def detached_boot_evidence(text,expected,rel):
    # Exact previous cold parser except USB_STATE=CONFIGURED is not required
    # during the intentionally disconnected phase. No fabricated USB marker.
    i=text.rfind('U-Boot 2026.01-dirty')
    if i<0:return False
    s=text[i:].replace('\r','');s=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',s)
    args=re.findall(r'(?m)^\[\s*\d+\.\d+\].*?Kernel command line: (.*)$',s)
    return bool(re.search(r'^Loading Environment from MMC\.\.\. Reading from (?:redundant )?MMC\(0\)\.\.\. OK\s*$',s,re.M) and s.count('NOTICE:  LDFW Decryption success')>=5 and re.search(r'Hit any key to stop autoboot:\s*0(?:\s|$)',s) and all(re.search(r'^'+str(n)+r' bytes read in ',s,re.M) for n in (46926148,161412,2764600)) and re.search(r'^Starting kernel \.\.\.\s*$',s,re.M) and 'Linux version '+rel+' ' in s and args==[expected] and '[stage1-storage] Root identity matched: /dev/mmcblk0p24' in s and '[stage1-storage] Handing PID1 to /sbin/init (systemd)' in s and not re.search(r'^=>\s*|Kernel panic|E850_BOOT_LOAD_FAILED|E850_CORE STOP',s,re.M))
def shutdown(a,fd,code,cold):
    ps=Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe');need(ps.is_file(),'PowerShell missing');enc=base64.b64encode(code.encode('utf-16-le')).decode('ascii');need(len(enc)<24000,'PowerShell length bound')
    p=subprocess.Popen([str(ps),'-NoProfile','-NonInteractive','-EncodedCommand',enc],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);buf=''
    try:
        end=time.monotonic()+60
        while time.monotonic()<end:
            buf+=a.read_uart(fd,.25);need(len(buf)<2_000_000,'Shutdown UART bound')
            if p.poll() not in (None,0):break
            if cold.shutdown_evidence(buf):break
        raw,_=p.communicate(timeout=8);a.note(raw.decode(errors='replace')+'\nRC='+str(p.returncode));need(p.returncode==0 and b'ORDERLY_POWEROFF_REQUEST_SENT' in raw,'Shutdown request not confirmed')
        need(cold.shutdown_evidence(buf),'Orderly shutdown not established; do not cut power')
        # Capture delayed secondary-CPU shutdown warning before physical confirmation.
        buf+=a.read_uart(fd,3);return buf
    finally:
        if p.poll() is None:p.terminate();p.communicate(timeout=5)

def worker(result):
    need(os.geteuid()==0 and result.parent.resolve()==P.resolve() and re.fullmatch(PREFIX+r'\d{8}-\d{6}-[0-9a-f]{6}',result.name) and result.is_dir() and not result.is_symlink(),'Invalid UART worker')
    c=context();b,off,h,ov,f,ctx,k,ops=c;z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x;q=lambda cmd,timeout=45:m.query(a,cmd,timeout)
    with (result/'power-uart.log').open('xb') as a.LOG:
        need(ov.confirm('POWER-TEST','New HDMI service installed, not started. Approve one orderly poweroff and physical POWER-only boot with ACM unplugged and HDMI connected. Keep DC and FTDI, OV connected, cooling and recovery available. No reset, no U-Boot input, no forced cut.'),'POWER approval absent; new service remains installed, not started')
        a.host_guard();ctl.uart_guard(a,as_root=True);need(f.native(m,a,d,expected)==BOOT,'Current boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d);current_phase(c,result,False)
        try:jsonwrite(result/'rtc-before.json',rtc_sample(q))
        except Exception as ex:jsonwrite(result/'rtc-before.json',{'status':'NOT_ESTABLISHED','error':str(ex)})
        code=poweroff_code(f,ctl,m,a,default,saved,expected)
        with f.serial(a) as fd:
            log=shutdown(a,fd,code,cold)
            if 'SMP: failed to stop secondary CPUs' in log:note('SMP shutdown warning retained; verify board physically OFF')
            need(input('Type OFF only if board is physically OFF (not just black screen): ').strip()=='OFF','Physical OFF not confirmed; do not press POWER');off_start=time.monotonic()
            note('Board OFF: remove USB ACM, connect HDMI and select input. Keep DC supply, FTDI, OV5647 unchanged.')
            need(input('Type HDMI-READY only after cable swap with board still OFF: ').strip()=='HDMI-READY','Cable swap not confirmed; do not press POWER')
            left=max(0,60-(time.monotonic()-off_start))
            if left:note('Keeping board OFF for a total of at least 60 seconds for RTC comparison. Do not press POWER yet.');time.sleep(left)
            seconds=time.monotonic()-off_start;note('NOW press POWER briefly ONCE. Do not hold/repeat. UART receive only; keep ACM disconnected.')
            text=a.read_uart(fd,180,lambda v:detached_boot_evidence(v,expected,base.REL));ok=detached_boot_evidence(text,expected,base.REL)
            # Continue passive observation so the autonomous service can finish.
            text+=a.read_uart(fd,90);ok=detached_boot_evidence(text,expected,base.REL)
            note('UART detached boot evidence '+('PASS' if ok else 'NOT ESTABLISHED; no retry'))
            obs=input('HDMI observation LOGIN / OTHER / BLACK / NO-SIGNAL / NOT-SEEN: ').strip().upper()
            if obs not in ('LOGIN','OTHER','BLACK','NO-SIGNAL','NOT-SEEN'):obs='NOT-SEEN'
            jsonwrite(result/'power-observation.json',{'uart_boot_evidence':ok,'operator_observation':obs,'confirmed_off_seconds':seconds,'usb_removed_before_power':True,'host_boot_commands':False,'dc_kept_connected':True,'shutdown_smp_warning':'SMP: failed to stop secondary CPUs' in log})
        note('Remove HDMI and reconnect original USB ACM port. Do not reset or power cycle.')
        need(input('Type ACM-READY after USB ACM enumerates: ').strip()=='ACM-READY','ACM not confirmed; preserve evidence')

POST=r'''
def unit_status(name):
    r=subprocess.run(['systemctl','show',name,'-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus','-p','ConditionResult'],capture_output=True,text=True,timeout=10);need(r.returncode==0,'Unit status unavailable '+name);return dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)
def await_units():
    end=time.monotonic()+150
    while True:
        statuses={n:unit_status(n) for n in ('e850-platform.service',UNIT)}
        if all(x.get('ActiveState') in ('active','failed') or (x.get('ActiveState')=='inactive' and x.get('ConditionResult')=='no') for x in statuses.values()):return statuses
        need(time.monotonic()<end,'Startup still pending; no kill/retry');time.sleep(2)
rc=1;mon=None;report={'boot':BOOT,'rc':1};k=b''
try:
    need(os.geteuid()==0 and read('/proc/1/comm')=='systemd' and os.uname().release==REL and read('/proc/cmdline')==EXPECTED and read('/proc/sys/kernel/random/boot_id')==BOOT and BOOT!=OLD_BOOT,'Wrong new boot')
    report['services']=await_units();want={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainStatus':'0','ConditionResult':'yes'};need(all(x==want for x in report['services'].values()),'One or more autonomous services failed')
    state();check_staged();check_env();verify_new(active=True);core=fresh_anchor();bridge=P('/run/e850-hdmi-init/kernel.kmsg').read_bytes();need(bridge.startswith(core) and split(bridge)[0][0]==0,'HDMI/core log prefix differs');mon=Monitor();mon.drain();state();mon.drain();need(log.read_bytes().startswith(bridge),'Live HDMI log prefix differs');backup();report['temperatures']=temps();report['frequencies']=freq();report['after_reconnect_inventory']=inventory();report['core_prefix']=[len(core),hashlib.sha256(core).hexdigest()];report['bridge_prefix']=[len(bridge),hashlib.sha256(bridge).hexdigest()];report['rc']=rc=0
except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);print('STOP:',ex,flush=True)
finally:
    if mon:mon.close()
    with zipfile.ZipFile(STAGE/'result.zip','x',zipfile.ZIP_DEFLATED) as zz:
        for src,name in ((P('/run/e850-platform-startup.log'),'core-startup.log'),(P('/run/e850-hdmi-init.log'),'hdmi-startup.log'),(P('/run/e850-hdmi-init/result.json'),'hdmi-result.json'),(log,'kernel.kmsg'),(STAGE/'boot1-env.bin','boot1-env.bin')):
            if src.is_file() and not src.is_symlink() and src.stat().st_size<=8*1024*1024:zz.write(src,name)
        # On failure before the final monitor starts, still retain available log.
        if not log.is_file():
            for src in (P('/run/e850-hdmi-init/kernel.kmsg'),P('/run/e850-platform-startup.kmsg')):
                if src.is_file() and not src.is_symlink() and src.stat().st_size<=8*1024*1024:zz.write(src,'partial-kernel.kmsg');break
        zz.writestr('result.json',json.dumps(report,sort_keys=True))
    raw=(STAGE/'result.zip').read_bytes();print('AUTONOMOUS_ARCHIVE',len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
sys.exit(rc)
'''
def post_source(h,promote,ins,base,expected,mf,required,manifest,prof,boot,files):
    s=prefix_source(promote,base,expected,mf,required,boot)+staged_source(manifest,prof)+decl(UNIT=UNIT,DEST=DEST,FILES=files,OLD_BOOT=BOOT)+install_helpers(ins)+INSTALL.split('def new_install(mon):',1)[0]+INVENTORY+FRESH+POST
    compile(s,'post POWER collector','exec');return s.encode()
def post(c,result):
    b,off,h,ov,f,ctx,k,ops=c;z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x;q=lambda cmd,timeout=45:m.query(a,cmd,timeout)
    obs=json.loads((result/'power-observation.json').read_text());need(obs['usb_removed_before_power'] is True and obs['host_boot_commands'] is False,'Physical observation absent')
    out=q('cat /proc/sys/kernel/random/boot_id',30);ids=re.findall(r'(?m)^([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\s*$',out);need(len(ids)==1 and ids[0]!=BOOT,'No fresh boot; no retry');boot=ids[0]
    # Raw RTC sample before any host time adjustment; none is performed here.
    try:jsonwrite(result/'rtc-comparison.json',rtc_compare(json.loads((result/'rtc-before.json').read_text()),rtc_sample(q),obs['confirmed_off_seconds']))
    except Exception as ex:jsonwrite(result/'rtc-comparison.json',{'status':'NOT_ESTABLISHED','error':str(ex)})
    files=boot_files(b,h,ctx,ops);need(json.loads((result/'installed-plan.json').read_text())=={n:ident(v) for n,v in files.items()},'Installed plan changed')
    src=post_source(h,promote,ins,base,expected,mf,required,manifest,prof,boot,files);stage='/run/'+result.name+'-collect';out=ins.run_code(e,q,r15,stage,src,timeout=240)
    rows=re.findall(r'(?m)^AUTONOMOUS_ARCHIVE (\d+) ([0-9a-f]{64})\s*$',out);rc=re.findall(r'(?m)^AUTONOMOUS_RC=(\d+)\s*$',out);need(len(rows)==len(rc)==1,'Post archive marker absent')
    raw=promote.read_file(e,q,stage+'/result.zip',result/'target-result.zip',int(rows[0][0]),rows[0][1])
    with zipfile.ZipFile(io.BytesIO(raw)) as zz:
        need(zz.testzip() is None and len(zz.namelist())==len(set(zz.namelist())),'Post archive CRC');rj=json.loads(zz.read('result.json'));need(rj['boot']==boot and rj['rc']==int(rc[0]),'Post result identity')
        need(rj['rc']==0,'Autonomous startup/post guard STOP; see target-result.zip')
        need(set(zz.namelist())=={'core-startup.log','hdmi-startup.log','hdmi-result.json','kernel.kmsg','boot1-env.bin','result.json'},'Post archive inventory')
        br=json.loads(zz.read('hdmi-result.json'));b.verify_bridge(br);need(br['boot']==boot and 'AUTONOMOUS_HDMI_INIT_PASS;' in zz.read('hdmi-startup.log').decode(),'HDMI startup evidence differs')
        live=zz.read('kernel.kmsg');base.records(live);need(all(ident(live[:v[0]])==v for v in (rj['core_prefix'],rj['bridge_prefix'])) and zz.read('boot1-env.bin')==env,'Fresh log/env evidence differs')
    need(f.native(m,a,d,expected)==boot,'Final native state differs');ctl.samples(m,a,d);ctl.faults(m,a,d)
    # Keep separate results: physical output, HPD and RTC are not equivalent.
    final={'saved_profile_boot':'PASS' if obs['uart_boot_evidence'] else 'NOT_ESTABLISHED','autonomous_core_and_bridge':'PASS','physical_hdmi':'PASS' if obs['operator_observation']=='LOGIN' else 'NOT_ESTABLISHED','hpd':'DETECTED' if br['bridge']['hpd_after'] else 'NOT_DETECTED','rtc':json.loads((result/'rtc-comparison.json').read_text())['status'],'full_platform':'NOT_ESTABLISHED','inactive_candidates':['latest OV CSI/promotion','DVS','USB Host/Ethernet','WLBT','conditional NPU'],'boot':boot}
    jsonwrite(result/'acceptance.json',final);note('CURRENT_SAVED_PROFILE_POWER_RESULT '+json.dumps(final,sort_keys=True));need(final['saved_profile_boot']=='PASS' and final['physical_hdmi']=='PASS','Independent boot or physical display not established')

def session(result,log):
    c=context();b,off,h,ov,f,ctx,k,ops=c;z,promote,ins,x,mf,new,env=ctx;base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x;a.LOG=log
    need(ov.confirm('INSTALL-HDMI-BOOT','Confirm USB ACM connected, HDMI removed, Minicom closed, OV connected, cooling and physical recovery. Authorize only NEW HDMI service files and enable link; existing boot/env/service unchanged. No start until separately approved physical POWER trial.'),'Install approval absent')
    a.host_guard();r20.uart_preflight(ctl,a);need(f.native(m,a,d,expected)==BOOT,'Current saved boot differs');ctl.samples(m,a,d);ctl.faults(m,a,d);current_phase(c,result,True)
    r20.uart_preflight(ctl,a);subprocess.run(['sudo','-n','env','HOME='+str(Path.home()),'python3','-I',str(Path(__file__).resolve()),'--uart',str(result)],check=True)
    post(c,result)
def main():
    if len(sys.argv)==3 and sys.argv[1]=='--uart':worker(Path(sys.argv[2]));return 0
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run only');result=P/(PREFIX+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve state and files; no retry/reset/forced power cut';note(msg);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as zz:
        for p in sorted(result.iterdir()):
            if p.is_file() and not p.is_symlink():zz.write(p,p.name)
    with zipfile.ZipFile(out) as zz:need(zz.testzip() is None,'Archive CRC')
    note('UPLOAD ONLY '+str(out));return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:note('STOP: '+str(ex));sys.exit(1)

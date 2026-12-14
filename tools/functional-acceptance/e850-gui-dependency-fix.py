#!/usr/bin/env python3
"""Add two exact missing Bookworm GUI dependencies; reuse staged workers and run local GUI once."""
import base64,gzip,hashlib,inspect,io,json,os,re,shlex,sys,tarfile,time,types,urllib.request,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'
OLD='e850-gui-functional-20261214-210814-c0a422'; OLD_SHA='0ce4a4fe026995100ee04aa50ab5c809f37124cf68cafca9ea3c6c634c416c57'
GUI='e850-gui-functional.py'; GUI_SHA='4f9feb397f4bf705a929b40d6d52d84865ee793725373d9146fb24939fb8e201'
GUI_SRC='f9a96eb033d42e143aac68311c2006ad700df86e4ddc0d7c6632c2f513cdc0ca'
RX_SRC='c3e476147bedd609a7d91d7ca68622ff9e7963cfc6da88820285bd1a7b82fb2c'
PREFIX=[153793,'cbedbb05603fba558b9e0bc294d2ca470a5d4c1eeccccbf55f99b959ab62d4f9']
STATUS='cffa68de9d775f0bae565dff265eb82da1fe82a05cfe06d92ef4073880481f68'
CHECK=[458,'709e615aaedac6895dd6768f8472d56e3bac0fc546609e543642172aaaf4f8ae']
PREVIOUS_RX='/run/e850-headless-install-20261214-183748-c00e55-rx/resume-run.py'
PREVIOUS_GUI='/run/'+OLD+'-gui/network-worker.py'
DEBS={
 'tigervnc-tools_1.12.0+dfsg-8_arm64.deb':[21156,'2fc8cf04ae4bf5deb98969f9c31e85f27edd6338d0ad2d80942847b90947bbde','t/tigervnc/'],
 'xfonts-base_1.0.5+nmu1_all.deb':[5895292,'24446137c63de94283dc808eef438918e243f518629844289a5af50a8e0aec23','x/xfonts-base/']}
NAMES={'tigervnc-tools':'1.12.0+dfsg-8','xfonts-base':'1.0.5+nmu1'}
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):return [p.stat().st_size,sha(p.read_bytes())]
def load(root,n,h):
    p=root/n;b=p.read_bytes();need(p.is_file() and not p.is_symlink() and sha(b)==h,'Helper differs '+n);m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m

def evidence(root):
    p=root/(OLD+'.zip');need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==OLD_SHA,'Last result differs')
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None,'Last ZIP CRC');j=json.loads(z.read('summary.json'))
    t=j['target'];need(j['status']=='STOP' and 'RuntimeError: GUI executable missing' in t['worker.log'] and t['package-check.json']['installed']==133 and t['package-check.json']['dpkg_audit']=='PASS' and t['package-check.json']['status_sha256']==STATUS and t['prefix_ok'] and t['files']['kernel.kmsg']==PREFIX and t['files']['package-check.json']==CHECK,'Actual prior evidence differs')

def download(out):
    manifest={}
    for name,(n,h,folder) in DEBS.items():
        p=out/name;url='https://deb.debian.org/debian/pool/main/'+folder+name
        with urllib.request.urlopen(url,timeout=40) as r:b=r.read(n+1)
        need(len(b)==n and sha(b)==h,'Official package digest differs '+name);p.open('xb').write(b);manifest[name]=[n,h]
    tar=out/'packages.tar'
    with tarfile.open(tar,'x') as t:
        for name,(n,h) in sorted(manifest.items()):
            i=tarfile.TarInfo(name);i.size=n;i.mode=0o600
            with (out/name).open('rb') as f:t.addfile(i,f)
    return manifest,ident(tar)

def replace(s,old,new):
    need(s.count(old)==1,'Source anchor differs '+old[:80]);return s.replace(old,new,1)
def constant(s,k,v):
    s,n=re.subn(r'(?m)^'+re.escape(k)+r'=.*$',lambda m:k+'='+repr(v),s);need(n==1,'Constant differs '+k);return s

def rx_patch(s,manifest,bundle,rx):
    for k,v in [('PKGS',manifest),('BUNDLE',bundle),('RX',rx),('STATUS_SHA',STATUS),('PREFIX_ID',PREFIX)]:s=constant(s,k,v)
    return s

# Reuse prior verified GUI implementation; replace only its failed entrypoint.
INSTALL=r'''
def preview_phase(mon):
    guard(mon);check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM role differs');env_after();no_package_tasks()
    old=P(PREVIOUS_GUI).parent;need(ident(old/'package-check.json')==CHECK and b'RuntimeError: GUI executable missing' in (old/'worker.log').read_bytes(),'Prior GUI result differs')
    r=subprocess.check_output(['systemctl','show',old.name+'.service','-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus'],text=True,timeout=8);need(dict(x.split('=',1) for x in r.splitlines())=={'ActiveState':'failed','SubState':'failed','Result':'exit-code','ExecMainStatus':'1'},'Previous GUI not terminal failed')
    need(ident('/var/lib/dpkg/status')[1]==STATUS,'Previously verified dpkg status changed');need(shutil.disk_usage('/').free>=100*1024*1024,'Insufficient root free')
    folder=P(RX)/'debs';need(json.loads((P(RX)/'package-result.json').read_text())=={'boot':BOOT,'files':2,'bundle':BUNDLE,'scope':'STAGED_TMPFS_ONLY'},'New package staging differs')
    need(folder.is_dir() and not folder.is_symlink() and set(p.name for p in folder.iterdir())==set(ADD),'Supplement inventory differs');paths=[]
    for n,v in sorted(ADD.items()):
        p=folder/n;need(ident(p)==v,'Package hash differs '+n);paths.append(str(p))
    for n in ('sources.d','lists','archives','methods'):(STAGE/n).mkdir(mode=0o755)
    (STAGE/'sources.list').touch(exist_ok=False)
    for n in ('file','copy','store'):
        p=P('/usr/lib/apt/methods')/n;need(p.is_file() and os.access(p,os.X_OK),'APT method absent');(STAGE/'methods'/n).symlink_to(p)
    args=['apt-get','-o','Dir::Etc::sourcelist='+str(STAGE/'sources.list'),'-o','Dir::Etc::sourceparts='+str(STAGE/'sources.d'),'-o','Dir::State::lists='+str(STAGE/'lists'),'-o','Dir::Cache::archives='+str(STAGE/'archives'),'-o','Dir::Bin::Methods='+str(STAGE/'methods'),'--no-remove','--no-install-recommends','install']
    def apt(opt):
        r=subprocess.run(args[:1]+opt+args[1:]+paths,capture_output=True,text=True,timeout=60,env=dict(os.environ,LC_ALL='C'));need(r.returncode==0,'APT precheck failed '+(r.stdout+r.stderr)[-500:]);return r.stdout
    plan=apt(['-s']);(STAGE/'apt-plan.log').write_text(plan);got=re.findall(r'(?m)^Inst ([^\s:]+)(?::arm64)? (.*)$',plan);need(not re.search(r'(?m)^Remv ',plan) and len(got)==2 and set(n for n,v in got)==set(NAMES) and all(v.startswith('('+NAMES[n]+' ') for n,v in got),'APT plan not exact two new packages')
    uris={}
    for l in apt(['--print-uris','-y']).splitlines():
        if not l.startswith("'"):continue
        m=re.fullmatch(r"'([^']+)'\s+\S+\s+(\d+)(?:\s+.*)?",l);need(m and m[1].startswith('file:'),'Nonlocal APT URI');p=unquote(m[1][5:]);need(p not in uris,'Duplicate URI');uris[p]=int(m[2])
    need(uris=={str(folder/n):v[0] for n,v in ADD.items()},'APT URI differs');guard(mon);wait_arm(mon);guard(mon);state();no_package_tasks();need(ident('/var/lib/dpkg/status')[1]==STATUS,'dpkg changed after approval')
    error=None;end=time.monotonic()+300
    with (STAGE/'apt-install.log').open('xb') as f:
        child=subprocess.Popen(args[:1]+['-y']+args[1:]+paths,stdout=f,stderr=subprocess.STDOUT,env=dict(os.environ,LC_ALL='C',DEBIAN_FRONTEND='noninteractive'))
        while child.poll() is None:
            try:guard(mon)
            except Exception as ex:
                if error is None:error=str(ex);print('HOLD '+error+'; do not signal dpkg',flush=True)
            if time.monotonic()>end and error is None:error='APT deadline exceeded'
            time.sleep(.5)
    print('SUPPLEMENT_APT_RC='+str(child.returncode),flush=True);need(child.returncode==0 and error is None,'Supplement install STOP '+str(error));guard(mon)
    audit=subprocess.run(['dpkg','--audit'],capture_output=True,timeout=20);need(audit.returncode==0 and not audit.stdout.strip() and not audit.stderr.strip(),'dpkg audit failed')
    rows=subprocess.check_output(['dpkg-query','-W','-f=${Package}\t${Version}\t${db:Status-Status}\n']+sorted(NAMES),text=True,timeout=10);need(dict((n,(v,s)) for n,v,s in (l.split('\t') for l in rows.splitlines()))=={n:(v,'installed') for n,v in NAMES.items()},'Supplement versions differ')
    tools={n:shutil.which(n) for n in ('Xtigervnc','openbox','xterm','xauth')};tools['vncpasswd']=shutil.which('tigervncpasswd') or shutil.which('vncpasswd');filejson('package-check.json',{'installed_prior':133,'additional':2,'dpkg_audit':'PASS','tools':tools,'temps':temps(),'status_sha256':ident('/var/lib/dpkg/status')[1]});need(all(tools.values()),'GUI executable missing '+str(tools));need((P('/usr/share/fonts/X11/misc')/'fonts.dir').is_file(),'Core font index absent')
    print('GUI_DEPENDENCIES_PASS',flush=True);state();r=gui_trial(mon,tools);state();env_after();guard(mon);r.update({'boot':BOOT,'installed':135,'temp_after_mC':temps(),'cleanup':'PASS'});filejson('network-result.json',r);print('LOCAL_GUI_FUNCTIONAL_PASS',flush=True)
'''

def gui_patch(s,manifest,bundle,rx):
    a=s.index('\ndef preview_phase(mon):');b=s.index('\nstate();mon=Monitor()',a);need(s.count('\ndef preview_phase(mon):')==1 and s.count('\nstate();mon=Monitor()')==1,'GUI entry differs')
    vals={'PREVIOUS_GUI':PREVIOUS_GUI,'CHECK':CHECK,'STATUS':STATUS,'ADD':manifest,'BUNDLE':bundle,'RX':rx,'NAMES':NAMES}
    s=s[:a]+'\n'+''.join(k+'='+repr(v)+'\n' for k,v in vals.items())+INSTALL+s[b:]
    return replace(s,"'-title','E850 GUI test','-e'","'-title','E850 GUI test','-fa','DejaVu Sans Mono','-e'")

# Direct short compressed patch commands; no 70 KB worker retransmission.
MAKE=r'''import hashlib,os,sys
from pathlib import Path
old,new,boot,want=sys.argv[1:];assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot
p=Path(old);assert p.is_file() and not p.is_symlink();raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==want
s=patch(raw.decode(),MANIFEST,BUNDLE,RX);compile(s,'patched worker','exec');d=Path(new);d.mkdir(mode=0o700);(d/'resume-run.py').open('xb').write(s.encode());print('PATCH_READY '+hashlib.sha256(s.encode()).hexdigest(),flush=True)
'''
def code_for(kind,manifest,bundle,rx):
    vals={'STATUS':STATUS,'PREFIX':PREFIX,'MANIFEST':manifest,'BUNDLE':bundle,'RX':rx,'PREVIOUS_GUI':PREVIOUS_GUI,'CHECK':CHECK,'NAMES':NAMES}
    if kind=='gui':vals['INSTALL']=INSTALL
    funcs=(need,replace,constant,rx_patch) if kind=='rx' else (need,replace,gui_patch)
    return 'import re\n'+''.join(k+'='+repr(v)+'\n' for k,v in vals.items())+''.join(inspect.getsource(f)+'\n' for f in funcs)+'patch='+('rx_patch' if kind=='rx' else 'gui_patch')+'\n'+MAKE

def rx_evidence(root,old):
    p=root/(old.OLD+'.zip');need(sha(p.read_bytes())==old.ZIP_SHA,'Original transfer archive differs')
    with zipfile.ZipFile(p) as z:
        text=z.read('session.log').decode();need('PACKAGE_TRANSFER_VERIFIED' in text,'Previous transfer not verified')
    packed=bytearray();final=False
    for o,v,h in re.findall(r'/run/'+old.OLD+r'-rx/resume-run\.py\.gz (\d+) ([A-Za-z0-9+/=]+) ([a-f0-9]{64}); printf',text):
        if int(o)==70508:
            need(v==RX_SRC and h==sha(packed),'Original RX final anchor differs');final=True;continue
        b=base64.b64decode(v,validate=True);need(int(o)==len(packed) and sha(b)==h,'Original RX chunk differs');packed.extend(b)
    raw=gzip.decompress(packed);need(final and sha(raw)==RX_SRC,'Original RX source differs');return raw

def make(q,e,r15,kind,manifest,bundle,rx,stage,old,digest,expected):
    s=code_for(kind,manifest,bundle,rx);compile(s,'patcher','exec');cmd=e.cmd(s,old,stage,BOOT,digest) if kind=='rx' else ''
    if cmd and len(cmd.encode())<3500:t=q(cmd,45)
    else:
        # Three short bounded chunks over the existing query helper, not the full worker.
        packed=gzip.compress(s.encode(),mtime=0);prep=stage+'-patch.gz'
        for i in range(0,len(packed),1400):
            chunk=packed[i:i+1400];script="import sys,os,hashlib,base64;from pathlib import Path;p=Path(sys.argv[1]);o=int(sys.argv[2]);b=base64.b64decode(sys.argv[3],validate=True);assert hashlib.sha256(b).hexdigest()==sys.argv[4];assert not p.is_symlink();f=p.open('xb' if o==0 else 'ab');assert f.tell()==o;f.write(b);f.close();print('PATCH_CHUNK_OK '+str(o+len(b)))"
            cmd='python3 -I -c '+shlex.quote(script)+' '+shlex.join([prep,str(i),base64.b64encode(chunk).decode(),sha(chunk)]);need(len(cmd.encode())<3500,'Patch chunk command length');t=q(cmd,30);need('PATCH_CHUNK_OK '+str(i+len(chunk)) in t.splitlines(),'Patch chunk unverified')
        script="import sys,gzip,hashlib;from pathlib import Path;p=Path(sys.argv.pop(1));h=sys.argv.pop(1);assert p.is_file() and not p.is_symlink();b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h;exec(compile(gzip.decompress(b),'patcher','exec'))"
        cmd='python3 -I -c '+shlex.quote(script)+' '+shlex.join([prep,sha(packed),old,stage,BOOT,digest]);t=q(cmd,45)
    h=re.findall(r'(?m)^PATCH_READY ([0-9a-f]{64})\s*$',t);need(h==[expected],'Target patch identity differs');return h[0]

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');out=P/('e850-gui-dependency-fix-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();start=time.monotonic();report={'status':'STOP','phase_seconds':{}};rc=1
    def phase(n):report['phase_seconds'][n]=round(time.monotonic()-start,2);print(n,flush=True)
    with (out/'session.raw.log').open('xb') as log:
        try:
            evidence(P);gui=load(P,GUI,GUI_SHA);old=gui.load(P,gui.HELPER,gui.HELPER_SHA);m0=gui.load(P,old.HELPER,old.HELPER_SHA);net=m0.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest0,packet,k0=z;base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
            orig=load(P,'e850-headless-install.py','d531e4ab3dce3c01a7dcdfd700ffb3ffea10f5000dd0b93773d6f6cb983aab52');res=load(P,'e850-headless-transfer-resume.py','d8eda3c1ac884973f82a25bb9795d0f15e9ff257ef63c0490e86c085cffef236');fresh=load(P,'e850-headless-fresh-install.py','32e06414c67f30ac8ba820db25ad8b8b417946901133644bf27ee0a72d1686a2')
            a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda cmd,t=45:m.query(a,cmd,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed');phase('ACM_NATIVE_PASS')
            need(ov.confirm('FIX-GUI','Approve staging and offline install of ONLY tigervnc-tools and xfonts-base, then bounded local non-root GUI test. Keep DC/ACM/FTDI/cooling/recovery; HDMI unplugged and Minicom closed. No reboot or existing-package upgrade.'),'Approval absent')
            manifest,bundle=download(out);report['packages']=manifest;phase('TWO_DEBS_VERIFIED');rx='/run/'+out.name+'-rx';stage='/run/'+out.name+'-gui';unit=out.name+'-gui.service'
            rx_raw=rx_evidence(P,old);gui_raw=gui.patch(old.patch(old.evidence(P)),gui.evidence(P));need(sha(gui_raw)==GUI_SRC,'Prior GUI source differs');rx_expected=sha(rx_patch(rx_raw.decode(),manifest,bundle,rx).encode());gui_expected=sha(gui_patch(gui_raw.decode(),manifest,bundle,rx).encode());report['rx_sha']=make(q,e,r15,'rx',manifest,bundle,rx,rx,PREVIOUS_RX,RX_SRC,rx_expected)
            common,ps=res.phase_ps(a.PS_COMMON,orig.PS);common,ps=fresh.failfast(common,ps);win='C:\\Users\\Public\\'+out.name+'\\packages.tar';ps=common+ps.replace('BOOT_ID',BOOT).replace('RX_STAGE',rx).replace('WINDOWS_BUNDLE',win).replace('BUNDLE_SHA',bundle[1]);need(len(base64.b64encode(ps.encode('utf-16-le')))<28000,'PS command length');code,t=a.powershell(ps,300);need(code==0 and 'PACKAGE_TRANSFER_VERIFIED' in t.splitlines(),'Supplement transfer STOP');phase('TWO_DEBS_STAGED')
            source_hash=make(q,e,r15,'gui',manifest,bundle,rx,stage,PREVIOUS_GUI,GUI_SRC,gui_expected);report['gui_sha']=source_hash;phase('PATCH_STAGED')
            try:
                # Existing launch's source check uses bytes; use returned exact source hash instead.
                src=stage+'/resume-run.py';dst=stage+'/network-worker.py';t=q(f'test -f {src} && test ! -e {dst} && mv -n {src} {dst} && test ! -e {src} && sha256sum {dst}',30);need(re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',t)==[source_hash],'Patched source differs')
                t=q(f'systemd-run --unit={unit} --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:{stage}/worker.log --property=StandardError=inherit /usr/bin/python3 -I {dst}; r=$?; echo NETWORK_LAUNCH_RC=$r',45);need(re.findall(r'(?m)^NETWORK_LAUNCH_RC=(\d+)\s*$',t)==['0'],'Launch failed')
                t=q(f'for i in $(seq 1 45); do if test -f {stage}/ready; then cat {stage}/ready; break; elif systemctl is-failed --quiet {unit}; then echo GUI_PRE_READY_FAILED; break; fi; sleep 1; done',60);need(t.splitlines().count('NETWORK_READY')==1,'Worker not ready');phase('INSTALL_PLAN_READY');net.arm(q,stage);phase('ARMED');end=time.monotonic()+420
                while True:
                    st=off.status(q('systemctl show '+unit+' -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30));report['unit']=st
                    if off.terminal(st):break
                    need(time.monotonic()<end,'Worker still active; no signal/retry');time.sleep(5)
                phase('TERMINAL')
            finally:
                try:
                    collect=gui.COLLECT.replace("'worker.log','xvnc.log'","'worker.log','apt-install.log','apt-plan.log','xvnc.log'");cmd=e.cmd(collect,stage,str(PREFIX[0]),PREFIX[1]);need(len(cmd.encode())<3500,'Collector command length');t=q(cmd,45);rows=[l[12:] for l in t.splitlines() if l.startswith('GUI_COMPACT ')];need(len(rows)==1,'Compact result missing');report['target']=json.loads(rows[0]);files=report['target']['files'];n=files.get('delta.kmsg',[0])[0]
                    if 0<n<=2*1024*1024:promote.read_file(e,q,stage+'/delta.kmsg',out/'delta.kmsg',*files['delta.kmsg'])
                except Exception as ex:report['collect_error']=str(ex)
            target=report.get('target',{});need(report.get('unit')=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'} and target.get('prefix_ok') and target.get('network-result.json',{}).get('boot')==BOOT and target['network-result.json']['cleanup']=='PASS' and target['files']['boot1-env.bin']==[len(env),sha(env)],'GUI acceptance not established');report['status']='PASS';rc=0;phase('GUI_PASS')
        except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);print('STOP:',ex,'; no retry/reset',flush=True)
    report['total_seconds']=round(time.monotonic()-start,2);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as zz:
        zz.write(out/'summary.json','summary.json')
        if (out/'delta.kmsg').is_file():zz.write(out/'delta.kmsg','delta.kmsg')
    with zipfile.ZipFile(dst) as zz:need(zz.testzip() is None,'Result CRC')
    print('UPLOAD:',dst,flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

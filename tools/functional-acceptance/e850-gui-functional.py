#!/usr/bin/env python3
"""Verify the completed install and run one isolated, bounded virtual desktop test.
No apt/dpkg writes, camera capture, RF/USB/boot change or persistent GUI service.
"""
import hashlib, inspect, io, json, os, re, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OLD='e850-gui-install-resume-20261214-185644-2c4a47'
RESULT_SHA='8ff3e62ea9285399141ad3c81bb034dbd206b4a9b356b8268112f6951e47c172'
HELPER='e850-gui-install-resume.py'; HELPER_SHA='dded6099dfa0b96771cab14288678902f7dc238b545c77404d598bcd57459f21'
SRC_SHA='e5391f3d5730e95585dd65107553be967cba5ad695e43ae185a1fee83541795c'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'
PREFIX=[153793,'cbedbb05603fba558b9e0bc294d2ca470a5d4c1eeccccbf55f99b959ab62d4f9']

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+p.name);return b

def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/(OLD+'.zip'),RESULT_SHA))) as z:
        need(z.testzip() is None,'Previous ZIP CRC');j=json.loads(z.read('summary.json'))
    need(j['unit']=={'Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1','ActiveState':'failed','SubState':'failed'},'Previous unit differs')
    t=j['target'];need('APT install STOP Temperature safety STOP LITTLE0 58000 rc=0' in t['worker.log'] and t['prefix_ok'] and t['files']['kernel.kmsg']==PREFIX and t['files']['delta.kmsg'][0]==0,'Previous thermal/installation evidence differs')
    return t['files']['apt-install.log']

# Embedded in the exact earlier target worker. No modifications to its state,
# temperature (<55 C), log-continuity, boot/env, camera-idle or storage guards.
RUNTIME=r'''
import pwd, secrets, signal, socket, tempfile
from urllib.parse import unquote

def package_expected(files):
    out={}
    for fn in files:
        need(fn.endswith('.deb'),'Unexpected package file');n,v,a=fn[:-4].split('_');need(n not in out and a in ('arm64','all'),'Package plan differs');out[n]=(unquote(v),a,'installed')
    need(len(out)==133,'Package plan size differs');return out

def package_rows(text):
    out={}
    for line in text.splitlines():
        n,v,a,s=line.split('\t');need(n not in out,'Duplicate installed package');out[n]=(v,a,s)
    return out

def no_package_tasks():
    for p in P('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            s=(p/'status').read_text();n=re.search(r'(?m)^Name:\s*(.+)$',s).group(1);st=re.search(r'(?m)^State:\s*(\S+)',s).group(1)
            need(st!='D' and n not in ('apt','apt-get','dpkg','unattended-upgr','apt.systemd.daily'),'Blocked/active package task '+n)
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue

def listeners(port):
    out=[]
    for fn in ('tcp','tcp6'):
        p=P('/proc/net')/fn
        if not p.is_file():continue
        for l in p.read_text().splitlines()[1:]:
            a=l.split();addr,pt=a[1].split(':')
            if int(pt,16)==port and a[3]=='0A':out.append(addr)
    return out

def local_only(addrs):
    return bool(addrs) and set(addrs)<= {'0100007F','00000000000000000000000001000000'}

def rfb_probe(sock):
    def exact(n):
        b=b''
        while len(b)<n:
            x=sock.recv(n-len(b));need(bool(x),'Short RFB handshake');b+=x
        return b
    ver=exact(12);need(ver in (b'RFB 003.007\n',b'RFB 003.008\n'),'RFB version differs');sock.sendall(ver)
    n=exact(1)[0];need(0<n<=16,'RFB security count');methods=list(exact(n));need(2 in methods and 1 not in methods,'Unexpected RFB security types');return ver.decode().strip(),methods

# Executed by the temporary unprivileged user, not root. An X11 window and
# EWMH window-manager property demonstrate a live desktop, not just binaries.
TK_CODE="""import ctypes as c, tkinter as tk, time
x=c.CDLL('libX11.so.6');x.XOpenDisplay.argtypes=[c.c_char_p];x.XOpenDisplay.restype=c.c_void_p
x.XDefaultRootWindow.argtypes=[c.c_void_p];x.XDefaultRootWindow.restype=c.c_ulong
x.XInternAtom.argtypes=[c.c_void_p,c.c_char_p,c.c_int];x.XInternAtom.restype=c.c_ulong
x.XGetWindowProperty.argtypes=[c.c_void_p,c.c_ulong,c.c_ulong,c.c_long,c.c_long,c.c_int,c.c_ulong,c.POINTER(c.c_ulong),c.POINTER(c.c_int),c.POINTER(c.c_ulong),c.POINTER(c.c_ulong),c.POINTER(c.POINTER(c.c_ubyte))]
x.XGetWindowProperty.restype=c.c_int;x.XFree.argtypes=[c.c_void_p];x.XCloseDisplay.argtypes=[c.c_void_p]
d=x.XOpenDisplay(None);assert d,'X display unavailable'
try:
 atom=x.XInternAtom(d,b'_NET_SUPPORTING_WM_CHECK',1);assert atom,'WM atom absent'
 typ=c.c_ulong();fmt=c.c_int();n=c.c_ulong();rem=c.c_ulong();ptr=c.POINTER(c.c_ubyte)()
 rc=x.XGetWindowProperty(d,x.XDefaultRootWindow(d),atom,0,1,0,0,c.byref(typ),c.byref(fmt),c.byref(n),c.byref(rem),c.byref(ptr))
 try:assert rc==0 and fmt.value==32 and n.value==1 and ptr and c.cast(ptr,c.POINTER(c.c_ulong))[0]!=0,'WM property absent'
 finally:
  if ptr:x.XFree(ptr)
finally:x.XCloseDisplay(d)
r=tk.Tk();r.title('E850 GUI functional test');tk.Label(r,text='E850 GUI OK').pack();r.update();time.sleep(.15);r.update();assert r.winfo_viewable() and r.winfo_width()>0;r.destroy();print('TK_WINDOW_MAPPED WM_PRESENT',flush=True)
"""

def gui_trial(mon,tools):
    u=pwd.getpwnam('nobody');need(u.pw_uid!=0 and u.pw_gid!=0,'Unprivileged test account unavailable')
    # A private temporary HOME and random VNC secret; no login/account changes.
    root=P(tempfile.mkdtemp(prefix='e850-gui-test-',dir='/tmp'));os.chown(root,u.pw_uid,u.pw_gid);os.chmod(root,0o700)
    xdir=P('/tmp/.X11-unix');made=False;procs=[];logs=[];display=None;port=None;result={};cleanup_errors=[]
    def ownfile(path,data):
        with path.open('xb') as f:f.write(data)
        os.chmod(path,0o600);os.chown(path,u.pw_uid,u.pw_gid)
    def start(label,args):
        guard(mon);f=(STAGE/(label+'.log')).open('xb');logs.append(f)
        p=subprocess.Popen([str(a) for a in args],stdout=f,stderr=subprocess.STDOUT,env=env,user=u.pw_uid,group=u.pw_gid,extra_groups=[],start_new_session=True);procs.append((label,p));return p
    def wait_for(label,fn,seconds):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            guard(mon)
            if fn():return
            time.sleep(.25)
        raise RuntimeError(label+' timeout')
    try:
        if not os.path.lexists(xdir):
            xdir.mkdir(mode=0o1777);made=True;os.chmod(xdir,0o1777)
        st=xdir.lstat();need(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o1777,'Unsafe X socket directory')
        for d in range(90,100):
            p=15900+d
            if not os.path.lexists(xdir/('X'+str(d))) and not os.path.lexists(P('/tmp')/('.X'+str(d)+'-lock')) and not listeners(p):display=d;port=p;break
        need(display is not None,'No unused test display/port')
        env={'HOME':str(root),'XDG_RUNTIME_DIR':str(root),'XDG_CONFIG_HOME':str(root/'config'),'XDG_CACHE_HOME':str(root/'cache'),'XDG_DATA_HOME':str(root/'data'),'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C','DISPLAY':':'+str(display),'XAUTHORITY':str(root/'Xauthority'),'LIBGL_ALWAYS_SOFTWARE':'1'}
        ownfile(root/'Xauthority',b'')
        def short(args,data=None):
            guard(mon);r=subprocess.run([str(a) for a in args],input=data,capture_output=True,env=env,user=u.pw_uid,group=u.pw_gid,extra_groups=[],timeout=5);need(r.returncode==0,'Temporary GUI authentication preparation failed');guard(mon);return r.stdout
        short([tools['xauth'],'-f',root/'Xauthority','add',env['DISPLAY'],'MIT-MAGIC-COOKIE-1',secrets.token_hex(16)])
        secret=secrets.token_hex(4).encode();encoded=short([tools['vncpasswd'],'-f'],secret+b'\n');need(len(encoded)==8,'VNC password encoding differs');ownfile(root/'vncpasswd',encoded);del secret,encoded
        xv=start('xvnc',[tools['Xtigervnc'],env['DISPLAY'],'-geometry','800x600','-depth','24','-localhost','yes','-rfbport',str(port),'-SecurityTypes','VncAuth','-PasswordFile',root/'vncpasswd','-nolisten','tcp','-auth',root/'Xauthority'])
        def server_ready():
            need(xv.poll() is None,'Xvnc exited');a=listeners(port)
            if a:need(local_only(a),'Non-loopback VNC listener')
            return bool(a) and (xdir/('X'+str(display))).is_socket()
        wait_for('Xvnc',server_ready,10)
        with socket.create_connection(('127.0.0.1',port),timeout=2) as sock:sock.settimeout(2);version,methods=rfb_probe(sock)
        guard(mon);wm=start('openbox',[tools['openbox'],'--sm-disable']);term=start('xterm',[tools['xterm'],'-title','E850 GUI test','-e','/bin/sleep','20'])
        pause(mon,1.5);need(wm.poll() is None and term.poll() is None,'Desktop process exited')
        tk=start('tk',['/usr/bin/python3','-I','-c',TK_CODE]);wait_for('Tk window',lambda:tk.poll() is not None,8)
        logs[-1].flush();need(tk.returncode==0 and 'TK_WINDOW_MAPPED WM_PRESENT' in (STAGE/'tk.log').read_text().splitlines(),'Tk/WM functional test failed');need(wm.poll() is None and term.poll() is None and xv.poll() is None and local_only(listeners(port)),'GUI changed during test')
        result={'xvnc':'PASS','rfb_version':version,'security_types':methods,'loopback_only':True,'openbox_wm_property':'PASS','xterm_process_alive':True,'tk_window_mapped':'PASS','uid_nonroot':True,'scope':'temporary local virtual desktop; no PC-side VNC authentication or physical HDMI proof'}
    finally:
        # Only terminate our own isolated userspace process groups, never a
        # driver probe, dpkg transaction, other service, or existing desktop.
        for label,p in reversed(procs):
            try:
                if p.poll() is None:
                    os.killpg(p.pid,signal.SIGTERM)
                    try:p.wait(timeout=3)
                    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
            except ProcessLookupError:p.poll()
            except Exception as ex:cleanup_errors.append(label+': '+str(ex))
        for f in logs:f.close()
        if port is not None and listeners(port):cleanup_errors.append('VNC listener remains')
        if display is not None and (os.path.lexists(xdir/('X'+str(display))) or os.path.lexists(P('/tmp')/('.X'+str(display)+'-lock'))):cleanup_errors.append('X socket/lock remains')
        if made:
            try:xdir.rmdir()
            except OSError:cleanup_errors.append('Temporary X socket directory not empty')
        if not cleanup_errors:shutil.rmtree(root)
        need(not cleanup_errors,'GUI cleanup STOP '+str(cleanup_errors))
    guard(mon);return result

def preview_phase(mon):
    guard(mon);check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM role differs');env_after();no_package_tasks()
    old=P('/run/'+PRIOR_INSTALL+'-install');need(ident(old/'apt-install.log')==PRIOR_APT,'Prior installation log differs')
    a=subprocess.run(['systemctl','show',old.name+'.service','-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus'],capture_output=True,text=True,timeout=8);need(a.returncode==0 and dict(x.split('=',1) for x in a.stdout.splitlines())=={'ActiveState':'failed','SubState':'failed','Result':'exit-code','ExecMainStatus':'1'},'Previous install state differs')
    need(b'APT install STOP Temperature safety STOP LITTLE0 58000 rc=0' in (old/'worker.log').read_bytes(),'Previous terminal error differs')
    audit=subprocess.run(['dpkg','--audit'],capture_output=True,text=True,timeout=20);need(audit.returncode==0 and not audit.stdout.strip() and not audit.stderr.strip(),'dpkg audit failed')
    expected=package_expected(PKGS);guard(mon)
    a=subprocess.run(['dpkg-query','-W','-f=${Package}\t${Version}\t${Architecture}\t${db:Status-Status}\n']+sorted(expected),capture_output=True,text=True,timeout=20);need(a.returncode==0 and package_rows(a.stdout)==expected,'Installed package/version closure differs');guard(mon)
    filejson('package-check.json',{'installed':133,'dpkg_audit':'PASS','status_sha256':ident('/var/lib/dpkg/status')[1],'temperature_mC':temps(),'cpu_policy_kHz':freq(),'root_free_bytes':shutil.disk_usage('/').free,'scope':'installation verification only'});print('GUI_PACKAGE_VERIFICATION_PASS',flush=True)
    tools={n:shutil.which(n) for n in ('Xtigervnc','openbox','xterm','xauth')};tools['vncpasswd']=shutil.which('tigervncpasswd') or shutil.which('vncpasswd');need(all(tools.values()),'GUI executable missing')
    wait_arm(mon);guard(mon);state();no_package_tasks();need(ident('/var/lib/dpkg/status')[1]==json.loads((STAGE/'package-check.json').read_text())['status_sha256'],'Package state changed')
    r=gui_trial(mon,tools);state();env_after();guard(mon);r.update({'boot':BOOT,'installed':133,'temp_after_mC':temps(),'cleanup':'PASS'});filejson('network-result.json',r);print('LOCAL_GUI_FUNCTIONAL_PASS',flush=True)
'''

def patch(raw,apt):
    need(sha(raw)==SRC_SHA,'Actual previous worker differs');s=raw.decode();a=s.index('\ndef preview_phase(mon):');b=s.index('\nstate();mon=Monitor()',a)
    need(s.count('\ndef preview_phase(mon):')==1 and s.count('\nstate();mon=Monitor()')==1,'Worker entry differs')
    s=s[:a]+'\nPRIOR_INSTALL='+repr(OLD)+'\nPRIOR_APT='+repr(apt)+'\n'+RUNTIME+s[b:];compile(s,'GUI functional worker','exec');return s.encode()

PREP=r'''import hashlib,sys
from pathlib import Path
old,new,boot,expected=sys.argv[1:];need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot,'Boot changed')
p=Path(old)/'network-worker.py';need(p.is_file() and not p.is_symlink(),'Previous worker absent');s=patch(p.read_bytes(),PRIOR_APT);need(sha(s)==expected,'Patched worker differs');d=Path(new);d.mkdir(mode=0o700);(d/'resume-run.py').open('xb').write(s);print('GUI_PATCH_READY',flush=True)
'''
COLLECT=r'''import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);n=int(sys.argv[2]);h=sys.argv[3];r={};files={}
for name in ('package-check.json','network-result.json','worker.log','xvnc.log','openbox.log','xterm.log','tk.log','kernel.kmsg','boot1-env.bin'):
 f=p/name
 if not f.is_file() or f.is_symlink():continue
 b=f.read_bytes();files[name]=[len(b),hashlib.sha256(b).hexdigest()]
 if name.endswith('.json'):r[name]=json.loads(b)
 elif name.endswith('.log'):r[name]=b[-1200:].decode(errors='replace')
 elif name=='kernel.kmsg':
  r['prefix_ok']=len(b)>=n and hashlib.sha256(b[:n]).hexdigest()==h
  if r['prefix_ok']:
   d=b[n:];(p/'delta.kmsg').open('xb').write(d);files['delta.kmsg']=[len(d),hashlib.sha256(d).hexdigest()]
r['files']=files;print('GUI_COMPACT '+json.dumps(r,ensure_ascii=True,separators=(',',':')),flush=True)
'''

def load(root,name,digest):
    p=root/name;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,digest),str(p),'exec'),m.__dict__);return m

def launch(q,stage,unit,src):
    a=stage+'/resume-run.py';b=stage+'/network-worker.py';t=q(f'test -f {a} && test ! -e {b} && mv -n {a} {b} && test ! -e {a} && sha256sum {b}',30);need(re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',t)==[sha(src)],'Worker identity differs')
    t=q(f'systemd-run --unit={unit} --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:{stage}/worker.log --property=StandardError=inherit /usr/bin/python3 -I {b}; r=$?; echo NETWORK_LAUNCH_RC=$r',45);need(re.findall(r'(?m)^NETWORK_LAUNCH_RC=(\d+)\s*$',t)==['0'],'GUI launch failed')
    t=q(f'for i in $(seq 1 45); do if test -f {stage}/ready; then cat {stage}/ready; break; elif systemctl is-failed --quiet {unit}; then echo GUI_PRE_READY_FAILED; break; fi; sleep 1; done',60);need(t.splitlines().count('NETWORK_READY')==1,'GUI worker not ready; no arm')

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');out=P/('e850-gui-functional-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();t0=time.monotonic();report={'status':'STOP','phase_seconds':{}};rc=1
    def phase(n):report['phase_seconds'][n]=round(time.monotonic()-t0,2);print(n,flush=True)
    with (out/'session.raw.log').open('xb') as log:
        try:
            apt=evidence(P);old=load(P,HELPER,HELPER_SHA);raw=old.patch(old.evidence(P));src=patch(raw,apt)
            m0=load(P,old.HELPER,old.HELPER_SHA);net=m0.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
            base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
            a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed; no repeat');phase('ACM_NATIVE_PASS')
            need(ov.confirm('TEST-GUI','Verify installed packages and one bounded non-root local-only virtual GUI test. Keep DC, ACM, FTDI, cooling and physical recovery; HDMI unplugged, Minicom closed. Existing <55 C safety gate. No apt/reboot/camera/network config.'),'GUI test approval absent')
            stage='/run/'+out.name+'-gui';unit=out.name+'-gui.service';prepstage='/run/'+out.name+'-prep'
            code=('import hashlib\nSRC_SHA='+repr(SRC_SHA)+'\nOLD='+repr(OLD)+'\nPRIOR_APT='+repr(apt)+'\nRUNTIME='+repr(RUNTIME)+'\n'+''.join(inspect.getsource(v)+'\n' for v in (need,sha,patch))+PREP).encode();compile(code,'target patcher','exec')
            r15.stage_runner(e,q,prepstage,code);t=q('python3 -I '+prepstage+'/resume-run.py /run/'+OLD+'-install '+stage+' '+BOOT+' '+sha(src),45);need('GUI_PATCH_READY' in t.splitlines(),'Patch staging failed');phase('PATCH_STAGED')
            try:
                launch(q,stage,unit,src);phase('PACKAGE_CHECK_READY');net.arm(q,stage);phase('GUI_ARMED');end=time.monotonic()+90
                while True:
                    status=off.status(q('systemctl show '+unit+' -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30));report['unit']=status
                    if off.terminal(status):break
                    need(time.monotonic()<end,'GUI worker still active; no retry');time.sleep(2)
                phase('GUI_TERMINAL')
            finally:
                try:
                    cmd=e.cmd(COLLECT,stage,str(PREFIX[0]),PREFIX[1]);need(len(cmd.encode())<3500,'Collector command length');s=q(cmd,45);rows=[l[len('GUI_COMPACT '):] for l in s.splitlines() if l.startswith('GUI_COMPACT ')];need(len(rows)==1,'Compact result missing');report['target']=json.loads(rows[0]);files=report['target']['files']
                    if 0<files.get('delta.kmsg',[0])[0]<=2*1024*1024:promote.read_file(e,q,stage+'/delta.kmsg',out/'delta.kmsg',*files['delta.kmsg'])
                except Exception as ex:report['collect_error']=str(ex)
            target=report.get('target',{});need(report.get('unit')=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'},'GUI worker did not pass');need(target.get('prefix_ok') and target.get('package-check.json',{}).get('installed')==133 and target.get('network-result.json',{}).get('boot')==BOOT and target['network-result.json']['cleanup']=='PASS' and target['files']['boot1-env.bin']==[len(env),sha(env)],'GUI result/env/prefix proof missing');report['status']='PASS';rc=0;phase('LOCAL_GUI_FUNCTIONAL_PASS')
        except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);print('STOP:',ex,'; preserve state; no retry/reset',flush=True)
    report['total_seconds']=round(time.monotonic()-t0,2);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as zz:
        zz.write(out/'summary.json','summary.json')
        if (out/'delta.kmsg').is_file():zz.write(out/'delta.kmsg','delta.kmsg')
    with zipfile.ZipFile(dst) as zz:need(zz.testzip() is None,'Result CRC')
    print('UPLOAD:',dst,flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

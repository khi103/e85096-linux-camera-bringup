#!/usr/bin/env python3
"""Same-boot install-only resume. Reuse verified /run packages; no reboot or resend."""
import base64, gzip, hashlib, inspect, io, json, os, re, time, types, zipfile, sys
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OLD='e850-headless-install-20261214-183748-c00e55'
ZIP_SHA='af1f6236a7901f34d75cabc6c3e194224169fb9aefb83be5f1451de0cbd7497f'
SRC_SHA='d1455c5a92f58da2ffeba947e9bda72612c08545896fd50e936cb16e4dc288a3'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'
PREV=[153793,'cbedbb05603fba558b9e0bc294d2ca470a5d4c1eeccccbf55f99b959ab62d4f9']
HELPER='e850-recovered-preview-wlan.py'; HELPER_SHA='7df7755fb1e054ef26dfe974f04ae29942562054c563b792d7d22ee04d3aa153'

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs: '+a[:65]); return s.replace(a,b,1)
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+str(p)); b=p.read_bytes(); need(sha(b)==h,'Hash differs '+p.name); return b

# Reuse the proven target worker; only repair the APT acquisition path and
# strengthen same-boot install-only preconditions. No change to fault guards.
APT=r'''    old=P(RX).parent/'e850-headless-install-20261214-183748-c00e55-install'
    failed=subprocess.check_output(['systemctl','show',old.name+'.service','-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus'],text=True,timeout=10)
    need(dict(x.split('=',1) for x in failed.splitlines())=={'ActiveState':'failed','SubState':'failed','Result':'exit-code','ExecMainStatus':'1'},'Old install not terminal failed')
    need(ident(old/'apt-install.log')==[2862,'2e0035a5ff7d5a01da1e9420d3e2c017514c0f47578fbf85dc72b414169f4a01'],'Previous APT error changed')
    need(json.loads((P(RX)/'package-result.json').read_text())=={'boot':BOOT,'bundle':BUNDLE,'files':133,'scope':'STAGED_TMPFS_ONLY'},'Staging marker differs')
    def idle_packages():
        for t in P('/proc').iterdir():
            if not t.name.isdigit():continue
            try:
                s=(t/'status').read_text();n=re.search(r'(?m)^Name:\s*(.+)$',s).group(1);st=re.search(r'(?m)^State:\s*(\S+)',s).group(1)
                need(st!='D' and n not in ('apt','apt-get','dpkg','unattended-upgr','apt.systemd.daily'),'Blocked or active package task '+t.name+' '+n)
            except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
    idle_packages()
    # Do not use --no-download: reproduced basename failure before dpkg.
    # The resolver sees only explicit local .debs and an empty source/list/cache.
    # The acquisition executable directory permits local file/copy/store only.
    from urllib.parse import unquote
    for n in ('sources.d','lists','archives','methods'):(STAGE/n).mkdir(mode=0o755)
    (STAGE/'sources.list').touch(exist_ok=False)
    for n in ('file','copy','store'):
        p=P('/usr/lib/apt/methods')/n;need(p.is_file() and os.access(p,os.X_OK),'APT local method missing '+n);(STAGE/'methods'/n).symlink_to(p)
    args=['apt-get','-o','Dir::Etc::sourcelist='+str(STAGE/'sources.list'),'-o','Dir::Etc::sourceparts='+str(STAGE/'sources.d'),'-o','Dir::State::lists='+str(STAGE/'lists'),'-o','Dir::Cache::archives='+str(STAGE/'archives'),'-o','Dir::Bin::Methods='+str(STAGE/'methods'),'--no-remove','--no-install-recommends','install']
    need(all(P(x).is_absolute() and P(x).parent==folder for x in paths),'Nonabsolute or unexpected package path')
    uris=subprocess.run(args[:1]+['--print-uris','-y']+args[1:]+paths,capture_output=True,text=True,timeout=90,env=dict(os.environ,LC_ALL='C'));(STAGE/'apt-uris.log').write_text(uris.stdout+uris.stderr);need(uris.returncode==0,'APT URI preflight failed')
    got={}
    for l in uris.stdout.splitlines():
        if not l.startswith("'"):continue
        m=re.fullmatch(r"'([^']+)'\s+\S+\s+(\d+)(?:\s+.*)?",l);need(m and m[1].startswith('file:'),'Nonlocal or malformed APT URI');p=unquote(m[1][5:]);need(p not in got,'Duplicate URI');got[p]=int(m[2])
    need(got=={str(folder/n):v[0] for n,v in PKGS.items()},'APT URI/size closure differs')'''
OLD_APT="    args=['apt-get','-o','Dir::Etc::sourcelist=/dev/null','-o','Dir::Etc::sourceparts=-','--no-download','--no-remove','--no-install-recommends','install']"

def patch(raw):
    need(sha(raw)==SRC_SHA,'Original target source differs');s=raw.decode()
    s=once(s,"PREFIX_ID=[147913, '90ad997bdabdb5cc072ce1b31d8c1c3a0bf99ce8525c3e292f8355f289d1649b']",'PREFIX_ID='+repr(PREV))
    s=once(s,OLD_APT,APT)
    s=once(s,"all(not v.startswith('[') for _,v in got)","all(v.startswith('('+names[n]+' ') for n,v in got)")
    s=once(s,"guard(mon);wait_arm(mon);guard(mon);state();need(ident('/var/lib/dpkg/status')[1]==STATUS_SHA,'dpkg changed after approval')","guard(mon);wait_arm(mon);guard(mon);state();idle_packages();need(ident('/var/lib/dpkg/status')[1]==STATUS_SHA,'dpkg changed after approval')")
    compile(s,'repaired install worker','exec');return s.encode()

def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/(OLD+'.zip'),ZIP_SHA))) as z:
        need(z.testzip() is None,'Prior ZIP CRC');k=z.read('install/kernel.kmsg');need([len(k),sha(k)]==PREV,'Prior kernel identity')
        need(b'PACKAGE_TRANSFER_VERIFIED' in z.read('session.log') and b'Pathname to install is not absolute' in z.read('install/apt-install.log'),'Prior failure differs')
        packed=bytearray();pat=r'/run/'+OLD+r'-install/resume-run\.py\.gz (\d+) ([A-Za-z0-9+/=]+) ([a-f0-9]{64}); printf'
        for o,v,h in re.findall(pat,z.read('session.log').decode()):
            if int(o)==71889:continue
            b=base64.b64decode(v,validate=True);need(int(o)==len(packed) and sha(b)==h,'Actual source chunk differs');packed.extend(b)
        need(len(packed)==27683,'Actual source length differs');return gzip.decompress(packed)

PREP=r'''import hashlib,os,sys
from pathlib import Path
old,new,boot,expected=sys.argv[1:];need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot,'Boot changed; no resend')
p=Path(old)/'network-worker.py';need(p.is_file() and not p.is_symlink(),'Old worker missing')
s=patch(p.read_bytes());need(sha(s)==expected,'Patched source mismatch');d=Path(new);d.mkdir(mode=0o700);(d/'resume-run.py').open('xb').write(s);print('INSTALL_PATCH_READY',flush=True)
'''
COLLECT=r'''import hashlib,json,re,sys
from pathlib import Path
p=Path(sys.argv[1]);old=int(sys.argv[2]);want=sys.argv[3];d={};files={}
for n in ('worker.log','apt-plan.log','apt-uris.log','apt-install.log','network-result.json','boot1-env.bin','kernel.kmsg'):
 f=p/n
 if f.is_file() and not f.is_symlink():
  b=f.read_bytes();files[n]=[len(b),hashlib.sha256(b).hexdigest()]
  if n in ('worker.log','apt-install.log'):d[n]=b[-2000:].decode(errors='replace')
  if n=='network-result.json':d['result']=json.loads(b)
  if n=='kernel.kmsg':
   d['prefix_ok']=len(b)>=old and hashlib.sha256(b[:old]).hexdigest()==want
   if d['prefix_ok']:
    delta=b[old:];(p/'delta.kmsg').open('xb').write(delta);files['delta.kmsg']=[len(delta),hashlib.sha256(delta).hexdigest()]
d['files']=files;print('COMPACT_RESULT '+json.dumps(d,ensure_ascii=True,separators=(',',':')),flush=True)
'''

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run')
    out=P/('e850-gui-install-resume-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();t0=time.monotonic();times={};report={'status':'STOP','phase_seconds':times};rc=1
    def phase(n):times[n]=round(time.monotonic()-t0,2);print(n,flush=True)
    with (out/'session.raw.log').open('xb') as log:
        try:
            src=patch(evidence(P));m0=types.ModuleType('previous');p=P/HELPER;m0.__file__=str(p);exec(compile(checked(p,HELPER_SHA),str(p),'exec'),m0.__dict__)
            net=m0.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
            base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
            a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t);need(f.native(m,a,d,expected)==BOOT,'Current boot changed; preserve; no resend');phase('ACM_NATIVE_PASS')
            stage='/run/'+out.name+'-install';unit=out.name+'-install.service';prepstage='/run/'+out.name+'-prep'
            code=('import hashlib\nSRC_SHA='+repr(SRC_SHA)+'\nPREV='+repr(PREV)+'\nOLD_APT='+repr(OLD_APT)+'\nAPT='+repr(APT)+'\n'+''.join(inspect.getsource(v)+'\n' for v in (need,sha,once,patch))+PREP).encode();compile(code,'target patcher','exec')
            # Only the compact patcher crosses ACM, not 86.5 MB or old worker.
            r15.stage_runner(e,q,prepstage,code);t=q('python3 -I '+prepstage+'/resume-run.py /run/'+OLD+'-install '+stage+' '+BOOT+' '+sha(src),45);need('INSTALL_PATCH_READY' in t.splitlines(),'Patch staging failed');phase('PATCH_STAGED')
            need(ov.confirm('INSTALL-GUI','Reuse exact existing /run packages; approve one offline install of 133 new packages. Keep DC, ACM, FTDI, cooling and recovery; HDMI unplugged, Minicom closed. No reboot, role or camera change.'),'Installation approval absent')
            try:
                net.launch(q,stage,unit,src);phase('OFFLINE_PLAN_READY');net.arm(q,stage);phase('INSTALL_ARMED')
                end=time.monotonic()+1000
                while time.monotonic()<end:
                    status=off.status(q('systemctl show '+unit+' -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30))
                    if off.terminal(status):break
                    time.sleep(8)
                need(off.terminal(status),'Install still running/unknown; no signal or retry');report['unit']=status;phase('INSTALL_TERMINAL')
            finally:
                # No full historical log or boot environment retransmission.
                try:
                    cmd=e.cmd(COLLECT,stage,str(PREV[0]),PREV[1]);need(len(cmd.encode())<3500,'Collector command length');s=q(cmd,60);rows=[l[len('COMPACT_RESULT '):] for l in s.splitlines() if l.startswith('COMPACT_RESULT ')];need(len(rows)==1,'Compact result missing');report['target']=json.loads(rows[0]);files=report['target']['files']
                    for n in ('delta.kmsg','apt-plan.log','apt-uris.log','apt-install.log'):
                        if n in files and 0<files[n][0]<=2*1024*1024:
                            try:promote.read_file(e,q,stage+'/'+n,out/n,*files[n])
                            except Exception as ex:report.setdefault('evidence_errors',{})[n]=str(ex)
                except Exception as ex:report['collect_error']=str(ex)
            target=report.get('target',{});need(report.get('unit')=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'},'Installation did not pass');need(target.get('prefix_ok') and target.get('result',{}).get('installed')==133 and target['result']['boot']==BOOT and target['result']['scope']=='GUI_PACKAGES_INSTALLED_NOT_DESKTOP_RUNNING' and target['files']['boot1-env.bin']==[len(env),sha(env)],'Result/env/prefix proof missing');need(f.native(m,a,d,expected)==BOOT,'Boot changed');report['status']='PASS';rc=0;phase('GUI_PACKAGES_INSTALL_PASS')
        except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);print('STOP:',ex,'; preserve state; no retry/reset',flush=True)
    report['total_seconds']=round(time.monotonic()-t0,2);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as zz:
        zz.write(out/'summary.json','summary.json')
        if (out/'delta.kmsg').is_file():zz.write(out/'delta.kmsg','delta.kmsg')
    with zipfile.ZipFile(dst) as zz:need(zz.testzip() is None,'Result CRC')
    print('UPLOAD:',dst,'; retain full raw logs in',out,flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

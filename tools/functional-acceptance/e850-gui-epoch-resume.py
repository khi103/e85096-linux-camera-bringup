#!/usr/bin/env python3
"""Resume two-package installation on the same boot, with exact Debian versions."""
import hashlib, inspect, json, os, re, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OLD='e850-gui-dependency-fix-20261214-212341-816bbe'
ZIP_SHA='1d13b616e4762cea941c773c4a705ced0719d3807bdb1214471a9175fac96ce7'
DEP='e850-gui-dependency-fix.py'; DEP_SHA='46e58c601b6ead20a07dc289547d4bf14689f9ccabaca379e47e74da13c96bb6'
SRC_SHA='c87d5e6f272094d2550d9332feabf45a98b3a247f86df61c9bd87a45e2ff81fb'
PREFIX=[154180,'4e75c7a8fdb99b4b516f545ac15cd37a49e7ceead1f5f00344dcc282cf9c5a46']
PLAN=[424,'77ddbd6a14be472dd7f09083af006903262a7804ead1235b79117f1acfaf5927']
WORKER=[1260,'02027cbdc4d2bd361dd4c830c90f03e6d2f5561a985f471a887e6728032500b0']
NAMES={'tigervnc-tools':'1.12.0+dfsg-8','xfonts-base':'1:1.0.5+nmu1'}
ARCH={'tigervnc-tools':'arm64','xfonts-base':'all'}
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'
RX='/run/'+OLD+'-rx'; FAILED='/run/'+OLD+'-gui'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def replace(s,a,b):
    need(s.count(a)==1,'Patch anchor differs '+a[:60]);return s.replace(a,b,1)
def load(root,n,h):
    p=root/n;need(p.is_file() and not p.is_symlink(),'Missing helper '+n);b=p.read_bytes();need(sha(b)==h,'Helper hash differs '+n);m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m

def plan_ok(plan):
    # Debian control Version is authoritative, not the filename (which can omit epoch).
    want={(n,NAMES[n],ARCH[n]) for n in NAMES}
    for op in ('Inst','Conf'):
        rows=[l for l in plan.splitlines() if l.startswith(op+' ')]
        parsed=[re.fullmatch(op+r' ([^\s:]+)(?::arm64)? \(([^\s]+) local-deb \[(arm64|all)\]\)',l) for l in rows]
        if len(parsed)!=2 or not all(parsed) or {m.groups() for m in parsed}!=want:return False
    return not re.search(r'(?m)^Remv ',plan) and bool(re.search(r'(?m)^0 upgraded, 2 newly installed, 0 to remove and \d+ not upgraded\.$',plan))

def evidence(root):
    p=root/(OLD+'.zip');need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==ZIP_SHA,'Latest ZIP differs')
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None,'ZIP CRC');j=json.loads(z.read('summary.json'));d=z.read('delta.kmsg')
    t=j['target'];need(j['status']=='STOP' and j['gui_sha']==SRC_SHA and 'RuntimeError: APT plan not exact two new packages' in t['worker.log'] and 'ARMED' not in j['phase_seconds'] and 'apt-install.log' not in t['files'] and t['prefix_ok'] and t['files']['kernel.kmsg']==PREFIX and t['files']['apt-plan.log']==PLAN and t['files']['worker.log']==WORKER,'Failure evidence differs')
    need(plan_ok(t['apt-plan.log']) and [len(d),sha(d)]==t['files']['delta.kmsg'],'Actual plan/delta differs');return j

# Apply only to the exact previous GUI worker. All existing hardware/thermal,
# monitor, package-state, local-only URI and cleanup guards stay in force.
EXTRA=r'''    failed=P(FAILED);need(failed.is_dir() and not failed.is_symlink(),'Previous stage missing')
    need(ident(failed/'network-worker.py')[1]==SRC_SHA and ident(failed/'apt-plan.log')==PLAN and ident(failed/'worker.log')==WORKER and ident(failed/'kernel.kmsg')==NEW_PREFIX,'Previous STOP evidence changed')
    need(not any(os.path.lexists(failed/n) for n in ('ready','arm','arm.tmp','apt-install.log')),'Previous install may have started')
    st=subprocess.check_output(['systemctl','show',failed.name+'.service','-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus'],text=True,timeout=8);need(dict(x.split('=',1) for x in st.splitlines())=={'ActiveState':'failed','SubState':'failed','Result':'exit-code','ExecMainStatus':'1'},'Previous dependency worker not terminal failed')
'''
META=r'''    actual={}
    for path in paths:
        fields=subprocess.check_output(['dpkg-deb','-f',path,'Package','Version','Architecture'],text=True,timeout=10);m=dict(line.split(': ',1) for line in fields.splitlines());n=m['Package'];need(n not in actual,'Duplicate package metadata');actual[n]=(m['Version'],m['Architecture'])
    need(actual=={n:(NAMES[n],ARCH[n]) for n in NAMES},'Package control metadata differs '+str(actual));print('DEB_CONTROL_VERSION_PASS',flush=True)
'''

def patch(s):
    s=replace(s,"NAMES={'tigervnc-tools': '1.12.0+dfsg-8', 'xfonts-base': '1.0.5+nmu1'}",'NAMES='+repr(NAMES)+'\nARCH='+repr(ARCH)+'\nFAILED='+repr(FAILED)+'\nSRC_SHA='+repr(SRC_SHA)+'\nPLAN='+repr(PLAN)+'\nWORKER='+repr(WORKER)+'\nNEW_PREFIX='+repr(PREFIX)+'\n'+inspect.getsource(plan_ok))
    s=replace(s,"PREFIX_ID=[153793, 'cbedbb05603fba558b9e0bc294d2ca470a5d4c1eeccccbf55f99b959ab62d4f9']",'PREFIX_ID='+repr(PREFIX))
    s=replace(s,"    old=P(PREVIOUS_GUI).parent;",EXTRA+"    old=P(PREVIOUS_GUI).parent;")
    s=replace(s,"    for n in ('sources.d','lists','archives','methods'):",META+"    for n in ('sources.d','lists','archives','methods'):")
    a=s.index(";got=re.findall(",s.index("    plan=apt(['-s'])"));b=s.index('\n',a)
    need('APT plan not exact two new packages' in s[a:b],'Old plan anchor differs')
    s=s[:a]+";need(plan_ok(plan),'APT exact version/architecture plan differs')"+s[b:]
    compile(s,'epoch-corrected worker','exec');return s

PREP=r'''import hashlib,inspect,sys,re
from pathlib import Path
old,new,boot,want=sys.argv[1:];need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot,'Boot changed')
p=Path(old);need(p.is_file() and not p.is_symlink(),'Prior worker missing');raw=p.read_bytes();need(sha(raw)==SRC_SHA,'Prior worker hash differs')
s=patch(raw.decode());b=s.encode();need(sha(b)==want,'Patched worker hash differs');d=Path(new);d.mkdir(mode=0o700);(d/'resume-run.py').open('xb').write(b);print('EPOCH_PATCH_READY',flush=True)
'''

def patcher():
    # Embed the exact plan parser source as a literal; inspect.getsource cannot
    # recover functions defined by compressed -c on the board.
    src=inspect.getsource(patch).replace('inspect.getsource(plan_ok)','PLAN_SOURCE')
    vals={k:globals()[k] for k in ('NAMES','ARCH','FAILED','SRC_SHA','PLAN','WORKER','PREFIX','EXTRA','META')};vals['PLAN_SOURCE']=inspect.getsource(plan_ok)
    return 'import re,hashlib\n'+''.join(k+'='+repr(v)+'\n' for k,v in vals.items())+''.join(inspect.getsource(f)+'\n' for f in (need,sha,replace))+src+'\n'+PREP

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');out=P/('e850-gui-epoch-resume-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();start=time.monotonic();report={'status':'STOP','phase_seconds':{}};rc=1
    def phase(n):report['phase_seconds'][n]=round(time.monotonic()-start,2);print(n,flush=True)
    with (out/'session.raw.log').open('xb') as log:
        try:
            j=evidence(P);dep=load(P,DEP,DEP_SHA);gui=dep.load(P,dep.GUI,dep.GUI_SHA);old=gui.load(P,gui.HELPER,gui.HELPER_SHA);m0=gui.load(P,old.HELPER,old.HELPER_SHA);net=m0.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest0,packet,k0=z;base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
            a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda cmd,t=45:m.query(a,cmd,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed; preserve existing files');phase('ACM_NATIVE_PASS')
            # Read only the verified small stage marker; reconstruct old worker
            # independently on WSL, rather than re-send packages or entire source.
            text=q('cat '+RX+'/package-result.json',30);rows=re.findall(r'(?ms)^\{\n.*?^\}',text);need(len(rows)==1,'Stage marker absent');marker=json.loads(rows[0]);bundle=marker['bundle'];need(type(bundle) is list and len(bundle)==2 and type(bundle[0]) is int and 5916448<=bundle[0]<=5950000 and re.fullmatch(r'[a-f0-9]{64}',bundle[1]),'Bundle identity malformed');need(marker=={'boot':BOOT,'files':2,'bundle':bundle,'scope':'STAGED_TMPFS_ONLY'},'Stage marker differs')
            manifest=j['packages'];need(manifest=={n:v[:2] for n,v in dep.DEBS.items()},'Package identities differ');gui_raw=gui.patch(old.patch(old.evidence(P)),gui.evidence(P));need(sha(gui_raw)==dep.GUI_SRC,'Base GUI source differs');raw=dep.gui_patch(gui_raw.decode(),manifest,bundle,RX);need(sha(raw.encode())==SRC_SHA,'Actual failed worker reconstruction differs');src=patch(raw).encode()
            stage='/run/'+out.name+'-gui';unit=out.name+'-gui.service';code=patcher();compile(code,'target patcher','exec');cmd=e.cmd(code,FAILED+'/network-worker.py',stage,BOOT,sha(src));need(len(cmd.encode())<3500,'Patch command too long');text=q(cmd,45);need('EPOCH_PATCH_READY' in text.splitlines(),'Patch not verified');phase('PATCH_STAGED')
            need(ov.confirm('FIX-GUI','Reuse staged two packages. Approve offline install of tigervnc-tools and xfonts-base only, then bounded non-root local GUI. Keep DC/ACM/FTDI/cooling/recovery, HDMI unplugged and Minicom closed. No reboot, resend or upgrade.'),'Approval absent')
            try:
                gui.launch(q,stage,unit,src);phase('INSTALL_PLAN_READY');net.arm(q,stage);phase('ARMED');end=time.monotonic()+420
                while True:
                    st=off.status(q('systemctl show '+unit+' -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30));report['unit']=st
                    if off.terminal(st):break
                    need(time.monotonic()<end,'Worker still active; no signal/retry');time.sleep(5)
                phase('TERMINAL')
            finally:
                try:
                    code=gui.COLLECT.replace("'worker.log','xvnc.log'","'worker.log','apt-install.log','apt-plan.log','xvnc.log'");cmd=e.cmd(code,stage,str(PREFIX[0]),PREFIX[1]);need(len(cmd.encode())<3500,'Collector command length');text=q(cmd,45);rows=[l[12:] for l in text.splitlines() if l.startswith('GUI_COMPACT ')];need(len(rows)==1,'Compact result missing');report['target']=json.loads(rows[0]);files=report['target']['files'];n=files.get('delta.kmsg',[0])[0]
                    if 0<n<=2*1024*1024:promote.read_file(e,q,stage+'/delta.kmsg',out/'delta.kmsg',*files['delta.kmsg'])
                except Exception as ex:report['collect_error']=str(ex)
            target=report.get('target',{});need(report.get('unit')=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'} and target.get('prefix_ok') and target.get('network-result.json',{}).get('boot')==BOOT and target['network-result.json']['cleanup']=='PASS' and target['network-result.json']['installed']==135 and target['files']['boot1-env.bin']==[len(env),sha(env)],'GUI acceptance not established');report['status']='PASS';rc=0;phase('GUI_PASS')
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

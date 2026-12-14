#!/usr/bin/env python3
"""Run the ABI-verified reference WLAN pair temporarily. No reinstall/reboot/scan/association."""
import ast, base64, hashlib, inspect, json, os, re, shlex, sys, tarfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
RESULT='e850-reference-integrate-20261214-222503-f92953.zip'; RESULT_SHA='c01ccc6461bf84432527bb61b9b1976f20484a290e645f6338116466372262f4'
GUI_PASS='e850-gui-idle-resume-20261214-213829-97231e.zip'; GUI_SHA='a1c934fff1f49080dad3909b765357fb19d93879a6ee6cacbfb5e85025a1cb20'
WLAN_PASS='e850-wlan-firmware-resume-20261214-152148-a85a15.zip'; WLAN_SHA='649bc99ce16290dc2ca26f1467ae7c51a77dabc69811514866f0ce0bfcf34306'
DEP='e850-gui-dependency-fix.py'; DEP_SHA='46e58c601b6ead20a07dc289547d4bf14689f9ccabaca379e47e74da13c96bb6'
WLAN_HELPER='e850-wlan-firmware-resume.py'; WLAN_HELPER_SHA='9ea0e31d432a491a17fbb32768e4eb8c3b40210328fbb84637c78f9ef8d57dd8'
IDLE_HELPER='e850-gui-idle-resume.py'; IDLE_SHA='6b21da29fced1672c9c293a08890ba2ee56653e2ca2b53310fc4118100291523'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'; CORE_LAST=1831; CORE_SHA='580208697564f4853d4f21313369ade03f7cffacdca994f10861d38948fd7d76'
PREFIX=[154180,'4e75c7a8fdb99b4b516f545ac15cd37a49e7ceead1f5f00344dcc282cf9c5a46']; STATUS='093a284122007e97c3219badc2312cd7f2a76c04ac3c73bcdd380779c4c43296'
FILES={'scsc_mx.ko':[442072,'0a77e3c9fc1374c9be53493fbac85049a714cf06fb70c6b3e641e30f4c8bf966'],'scsc_wlan.ko':[1913048,'04109247d72cbf349e008d25db117adf95e1229e32c9087f72348efcd5dd2ea9']}
OLD_WLAN_SOURCE='2e51243706e445c5bb3ba0b85bdeac3d99c185f5b41e3aafbe15fd9cf17fb098'
GUI_STAGE='/run/e850-gui-idle-resume-20261214-213829-97231e-gui'; GUI_RESULT_ID=[506,'3146d31560fb3a8c78b5b137ba9abf4e6e1539064efef01df80f3e4194f0f68c']
GOOD={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'}
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(p):return [p.stat().st_size,sha(p.read_bytes())]
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+p.name);return b
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m
def archive(root,name,h):
    import io
    z=zipfile.ZipFile(io.BytesIO(checked(root/name,h)));need(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'ZIP integrity '+name);return z
def evidence(root):
    with archive(root,RESULT,RESULT_SHA) as z:j=json.loads(z.read('summary.json'))
    need(j['status']=='HOST_INTEGRATION_CANDIDATES_ONLY' and j['wlan']['files']==FILES and j['wlan']['status']=='REFERENCE_PATCH_HOST_ABI_PASS_NOT_FOR_INSTALL' and j['wlan']['original_regdb_parser']=='UNCHANGED' and len(j['modules'])==10 and all(v['status']=='ABI_PASS' for v in j['modules'].values()) and j['export_diff_samsung_core']==j['export_diff_wireless_wlan']=={},'Integration evidence differs')
    work=Path.home()/'soc-project/linux510-out-base/r3-reference-integrated-8vtrgjjr/candidate';need(Path(j['wlan']['path'])==work and work.resolve(strict=True)==work,'Candidate path differs')
    for n,v in FILES.items():need((work/n).is_file() and not (work/n).is_symlink() and ident(work/n)==v,'Candidate module differs '+n)
    with archive(root,GUI_PASS,GUI_SHA) as z:g=json.loads(z.read('summary.json'))
    t=g['target'];need(g['status']=='PASS' and g['unit']==GOOD and t['prefix_ok'] and t['files']['kernel.kmsg']==PREFIX and t['files']['network-result.json']==GUI_RESULT_ID and t['package-check.json']['status_sha256']==STATUS and t['network-result.json']['boot']==BOOT and t['network-result.json']['cleanup']=='PASS','GUI proof differs')
    return work

def once(s,a,b):
    need(s.count(a)==1,'Source boundary differs '+a[:100]);return s.replace(a,b,1)
def constant(s,n,v):
    s,c=re.subn(r'(?m)^'+re.escape(n)+r'=.*$',lambda m:n+'='+repr(v),s);need(c==1,'Constant differs '+n);return s

# All target-side probes preserve original module, thermal, log, camera-idle,
# recovery and USB-role gates. The known DB format error remains observable.
RUNTIME=r'''
import stat
_base_guard=guard
_new_offset=PREFIX_ID[0]
def guard(mon):
    global _new_offset
    _base_guard(mon)
    with log.open('rb') as f:
        f.seek(_new_offset);tail=f.read();_new_offset=f.tell()
    need(not re.search(rb'CSIS_ERR_LOST_FS_VC|DTP detected|EXT4-fs error|EXT4-fs.*(?:aborted journal|remounting filesystem read-only)|Buffer I/O error|blk_update_request.*I/O error|Unexpected interrupt latency',tail,re.I),'New CSI/storage fault; preserve state')

def module_path(n):
    base=module_file(n)
    if n+'.ko' not in CANDIDATES:return base
    v=MODS[n];p=P(RX)/'debs'/(n+'.ko')
    need(ident(p)==CANDIDATES[n+'.ko'] and mi(p,'name').replace('-','_')==n and mi(p,'vermagic')==v['vermagic'] and sorted(x.replace('-','_') for x in mi(p,'depends').split(',') if x)==sorted(v['depends']),'Replacement metadata differs '+n)
    return p

def no_auto_connect():
    for n in ('wpa_supplicant@wlan0.service','NetworkManager.service','iwd.service','connman.service','systemd-networkd.service'):
        r=subprocess.run(['systemctl','is-active',n],capture_output=True,text=True,timeout=8)
        need(r.stdout.strip() in ('inactive','failed','unknown'),'Unexpected network manager '+n)
    need(not os.path.lexists('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf'),'Existing WLAN profile; no automatic activation')
    for p in P('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            if read(p/'comm')!='wpa_supplicant':continue
            a=(p/'cmdline').read_bytes().split(b'\0');need(not any(x.startswith((b'-i',b'-c')) for x in a[1:] if x),'Interface/configured supplicant active')
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue

def wifi_phase(mon):
    check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM not restored')
    need(ident('/var/lib/dpkg/status')[1]==GUI_STATUS and ident(P(GUI_STAGE)/'network-result.json')==GUI_RESULT_ID,'GUI install state differs');no_package_tasks(mon)
    need(not P('/sys/class/net/wlan0').exists() and not live('scsc_bt'),'Wireless already active; no repeat');no_auto_connect()
    need(shutil.which('iw') and shutil.which('ip'),'Wireless user tools missing')
    for n in WLAN_ORDER:
        need(not live(n),'Unexpected preloaded wireless module '+n);module_path(n);need(all(d in WLAN_ORDER or available(d) for d in MODS[n]['depends']),'Unreviewed dependency missing '+n)
    files=firmware_package();lib=P('/lib').resolve(strict=True);need(lib in (P('/lib'),P('/usr/lib')) and lib.is_dir(),'Unexpected /lib mapping');dest=P('/vendor/etc/wifi');link=lib/'etc/wifi';plan=firmware_plan(dest,link,lib,files)
    need(not plan[1] and plan[2],'Previously verified firmware not retained; no writes');filejson('firmware-plan.json',{'reused':len(plan[0]),'missing':0,'linked':True})
    wait_arm(mon);guard(mon);state();no_package_tasks(mon);no_auto_connect();need(firmware_plan(dest,link,lib,files)==plan,'Firmware changed')
    for n in WLAN_ORDER:
        need(not live(n) and all(available(d) for d in MODS[n]['depends']),'Unexpected module/dependency '+n)
        cmd(mon,['insmod',module_path(n)],25);need(live(n),'Module not Live '+n)
        print('REFERENCE_MODULE_LIVE '+n,flush=True)
    pause(mon,3);need(P('/sys/class/net/wlan0').is_dir(),'wlan0 not registered')
    # Reading this proc file causes a firmware panic. Only stat its permissions.
    panic=list(P('/proc/driver').glob('mxman_ctrl*/mx_panic'));need(len(panic)==1 and stat.S_IMODE(panic[0].stat().st_mode)==0o600 and panic[0].stat().st_uid==0,'Reference panic-file permissions differ')
    no_auto_connect();cmd(mon,['ip','link','set','dev','wlan0','up'],30);pause(mon,3)
    _,reg=cmd(mon,['iw','reg','get'],8,report=False)
    phy=(P('/sys/class/net/wlan0/phy80211')).resolve(strict=True).name;need(re.fullmatch(r'phy[0-9]+',phy),'WLAN phy identity differs')
    _,channels=cmd(mon,['iw','phy',phy,'info'],8,report=False)
    _,linktext=cmd(mon,['iw','dev','wlan0','link'],8,report=False)
    need('Not connected.' in linktext,'Unexpected association; preserve; no further network action')
    # Capture effective policy; do not start scans, country changes, WPA, DHCP or SSH.
    (STAGE/'regulatory.txt').write_text(reg);(STAGE/'channels.txt').write_text(channels)
    kernel=log.read_bytes()[PREFIX_ID[0]:].decode(errors='replace');markers={n:bool(re.search(p,kernel,re.I)) for n,p in [('firmware_start',r'MM_START_IND|SM_MSG_START_CFM'),('regdb_format_warning',r'Failed to read regdb freq_ranges|Error in reading regulatory|firmware_read.*size too small')]}
    need(markers['firmware_start'],'Firmware start marker not established')
    dvfs={p.name:{n:read(p/n) for n in ('cur_freq','min_freq','max_freq','governor') if (p/n).is_file()} for p in P('/sys/class/devfreq').glob('*')}
    guard(mon);state();env_after();guard(mon)
    filejson('network-result.json',{'boot':BOOT,'scope':'REFERENCE_WLAN_TEMPORARY_INIT_AND_EFFECTIVE_POLICY_ONLY','loaded':WLAN_ORDER,'candidate_files':CANDIDATES,'firmware_files':len(files),'panic_mode':'0600','wlan0':'UP_NOT_CONNECTED','markers':markers,'regulatory':reg[:3000],'channel_rows':[l.strip() for l in channels.splitlines() if re.search(r'\d+ MHz',l)][:120],'cpu_policy_kHz':freq(),'devfreq':dvfs,'temp_mC':temps(),'association':'NOT_RUN','gui':'PRIOR_PASS_NOT_REPEATED','ov_dvs':'STAGED_NOT_ACTIVATED'})
    print('REFERENCE_WLAN_INIT_COMPLETE',flush=True)
'''

def runtime(raw,rx,idle):
    need(sha(raw)==OLD_WLAN_SOURCE,'Prior actual WLAN source differs');s=raw.decode()
    for n,v in [('BOOT',BOOT),('LAST',CORE_LAST),('KMSG_SHA',CORE_SHA),('PREFIX_ID',PREFIX)]:s=constant(s,n,v)
    a=s.index('\ndef wifi_phase(mon):');b=s.index('\nFAULT +=',a);need(s.count('\ndef wifi_phase(mon):')==1,'WLAN entrypoint differs')
    vals={'RX':rx,'CANDIDATES':FILES,'GUI_STATUS':STATUS,'GUI_STAGE':GUI_STAGE,'GUI_RESULT_ID':GUI_RESULT_ID}
    s=s[:a]+'\n'+''.join(k+'='+repr(v)+'\n' for k,v in vals.items())+idle+'\n'+RUNTIME+s[b:]
    compile(s,'reference WLAN target','exec');return s.encode()

def package(out,work,worker):
    manifest={**FILES,'reference-worker.py':[len(worker),sha(worker)]};path=out/'packages.tar'
    import io
    with tarfile.open(path,'x') as t:
        for n,v in manifest.items():
            data=worker if n=='reference-worker.py' else checked(work/n,v[1]);need([len(data),sha(data)]==v,'Package input changed '+n)
            h=tarfile.TarInfo(n);h.size=len(data);h.mode=0o600;t.addfile(h,io.BytesIO(data))
    with tarfile.open(path,'r:') as t:need(set(t.getnames())==set(manifest) and all([len(b:=t.extractfile(n).read()),sha(b)]==v for n,v in manifest.items()),'Tar roundtrip differs')
    return manifest,ident(path)

PLACE=r'''import hashlib,sys,json,os
from pathlib import Path
rx,stage,boot,digest,bundle=sys.argv[1:];assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot
r=Path(rx);p=r/'debs/reference-worker.py';assert not r.is_symlink() and not p.is_symlink();b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==digest
assert json.loads((r/'package-result.json').read_text())=={'boot':boot,'files':3,'bundle':json.loads(bundle),'scope':'STAGED_TMPFS_ONLY'}
d=Path(stage);d.mkdir(mode=0o700);(d/'resume-run.py').open('xb').write(b);print('REFERENCE_WORKER_STAGED',flush=True)
'''
COLLECT=r'''import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);size=int(sys.argv[2]);want=sys.argv[3];d={};files={}
for n in ('worker.log','kernel.kmsg','boot1-env.bin','network-result.json','regulatory.txt','channels.txt','firmware-plan.json'):
 f=p/n
 if f.is_file() and not f.is_symlink():
  b=f.read_bytes();files[n]=[len(b),hashlib.sha256(b).hexdigest()]
  if n=='worker.log':d['worker_tail']=b[-1200:].decode(errors='replace')
  if n=='network-result.json':d['result']=json.loads(b)
  if n=='kernel.kmsg':
   d['prefix_ok']=len(b)>=size and hashlib.sha256(b[:size]).hexdigest()==want
   if d['prefix_ok']:
    delta=b[size:];(p/'delta.kmsg').open('xb').write(delta);files['delta.kmsg']=[len(delta),hashlib.sha256(delta).hexdigest()]
d['files']=files;print('REFERENCE_RESULT '+json.dumps(d,ensure_ascii=True,separators=(',',':')),flush=True)
'''
def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL --run');start=time.monotonic();out=P/('e850-reference-wlan-runtime-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();report={'status':'STOP','phase_seconds':{}};rc=1
    def phase(n):report['phase_seconds'][n]=round(time.monotonic()-start,2);print(n,flush=True)
    with (out/'session.raw.log').open('xb') as log:
        try:
            work=evidence(P);dep=load(P/DEP,DEP_SHA);wlan=load(P/WLAN_HELPER,WLAN_HELPER_SHA);idle=load(P/IDLE_HELPER,IDLE_SHA);gui=dep.load(P,dep.GUI,dep.GUI_SHA);old=gui.load(P,gui.HELPER,gui.HELPER_SHA);m0=gui.load(P,old.HELPER,old.HELPER_SHA)
            with archive(P,WLAN_PASS,WLAN_SHA) as z:raw=wlan.patch(z.read('prior-worker.py'));need(json.loads(z.read('wifi/plan.json'))['source']==sha(raw),'Actual WLAN source differs')
            rx='/run/'+out.name+'-rx';stage='/run/'+out.name+'-wlan';unit=stage.rsplit('/',1)[-1]+'.service';worker=runtime(raw,rx,idle.IDLE);mf,bundle=package(out,work,worker);report['bundle']=bundle;report['worker_sha256']=sha(worker)
            orig=dep.load(P,'e850-headless-install.py','d531e4ab3dce3c01a7dcdfd700ffb3ffea10f5000dd0b93773d6f6cb983aab52');res=dep.load(P,'e850-headless-transfer-resume.py','d8eda3c1ac884973f82a25bb9795d0f15e9ff257ef63c0490e86c085cffef236');fresh=dep.load(P,'e850-headless-fresh-install.py','32e06414c67f30ac8ba820db25ad8b8b417946901133644bf27ee0a72d1686a2')
            rx_raw=dep.rx_evidence(P,old);need(sha(rx_raw)==dep.RX_SRC,'RX source differs');dep.STATUS=STATUS;dep.PREFIX=PREFIX;rx_want=sha(dep.rx_patch(rx_raw.decode(),mf,bundle,rx).encode());phase('HOST_BUNDLE_VERIFIED')
            net=m0.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf0,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z;base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
            a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed');phase('ACM_NATIVE_PASS')
            need(ov.confirm('STAGE-WLAN','Confirm DC/ACM/FTDI, physical recovery, cooling, HDMI unplugged, Minicom closed. Stage only verified 2 WLAN modules plus worker in /run. No reboot, RF or persistent changes.'),'Staging approval absent')
            dep.make(q,e,r15,'rx',mf,bundle,rx,rx,dep.PREVIOUS_RX,dep.RX_SRC,rx_want)
            common,ps=res.phase_ps(a.PS_COMMON,orig.PS);common,ps=fresh.failfast(common,ps);win='C:\\Users\\Public\\'+out.name+'\\packages.tar';ps=common+ps.replace('BOOT_ID',BOOT).replace('RX_STAGE',rx).replace('WINDOWS_BUNDLE',win).replace('BUNDLE_SHA',bundle[1]);need(len(base64.b64encode(ps.encode('utf-16-le')))<28000,'PS command length');code,t=a.powershell(ps,300);need(code==0 and 'PACKAGE_TRANSFER_VERIFIED' in t.splitlines(),'Module transfer STOP');phase('WLAN_PAIR_STAGED')
            cmd=e.cmd(PLACE,rx,stage,BOOT,sha(worker),json.dumps(bundle,separators=(',',':')));need(len(cmd.encode())<3500,'Placement command length');need('REFERENCE_WORKER_STAGED' in q(cmd,45).splitlines(),'Worker placement unverified')
            try:
                src=stage+'/resume-run.py';dst=stage+'/network-worker.py';text=q(f'test -f {src} && test ! -e {dst} && mv -n {src} {dst} && test ! -e {src} && sha256sum {dst}',30);need(re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',text)==[sha(worker)],'Target worker differs')
                text=q(f'systemd-run --unit={unit} --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:{stage}/worker.log --property=StandardError=inherit /usr/bin/python3 -I {dst}; r=$?; echo NETWORK_LAUNCH_RC=$r',45);need(re.findall(r'(?m)^NETWORK_LAUNCH_RC=(\d+)\s*$',text)==['0'],'Launch failed')
                text=q(f'for i in $(seq 1 45); do if test -f {stage}/ready; then cat {stage}/ready; break; elif systemctl is-failed --quiet {unit}; then echo WLAN_PRE_READY_FAILED; break; fi; sleep 1; done',60);need(text.splitlines().count('NETWORK_READY')==1,'Worker not ready');phase('WLAN_READY')
                need(ov.confirm('TEST-WLAN','Authorize one temporary load of reference WLAN modules and original firmware start to inspect actual regulatory policy. No scan, association, country override, BT, reboot, persistent writes or retry. Recovery/cooling required.'),'WLAN trial approval absent');net.arm(q,stage);phase('ARMED');end=time.monotonic()+240
                while True:
                    st=off.status(q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30));report['unit']=st
                    if off.terminal(st):break
                    need(time.monotonic()<end,'Worker still active; no signal/retry');time.sleep(5)
                phase('TERMINAL')
            finally:
                try:
                    cmd=e.cmd(COLLECT,stage,str(PREFIX[0]),PREFIX[1]);need(len(cmd.encode())<3500,'Collector command length');text=q(cmd,45);rows=[l[len('REFERENCE_RESULT '):] for l in text.splitlines() if l.startswith('REFERENCE_RESULT ')];need(len(rows)==1,'Compact result missing');report['target']=json.loads(rows[0]);fs=report['target']['files']
                    for n in ('delta.kmsg','regulatory.txt','channels.txt'):
                        if n in fs and 0<fs[n][0]<=2*1024*1024:promote.read_file(e,q,stage+'/'+n,out/n,*fs[n])
                except Exception as ex:report['collect_error']=str(ex)
            target=report.get('target',{});r=target.get('result',{});need(report.get('unit')==GOOD and target.get('prefix_ok') and r.get('boot')==BOOT and r.get('wlan0')=='UP_NOT_CONNECTED' and r.get('candidate_files')==FILES and r.get('panic_mode')=='0600' and r.get('markers',{}).get('firmware_start') and target['files']['boot1-env.bin']==[len(env),sha(env)],'WLAN init acceptance not established')
            report['status']='WLAN_INIT_PASS_POLICY_REVIEW_REQUIRED';rc=0;phase(report['status'])
        except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);print('STOP:',ex,'; preserve state; no retry/reset',flush=True)
    report['total_seconds']=round(time.monotonic()-start,2);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for n in ('summary.json','delta.kmsg','regulatory.txt','channels.txt'):
            if (out/n).is_file():z.write(out/n,n)
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD:',dst,'; retain raw logs locally',flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

#!/usr/bin/env python3
"""Resume loaded WLAN and independent CPUFreq evidence; no module reload or reboot."""
import hashlib, json, os, re, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OLD='e850-reference-wlan-runtime-20261214-224030-b60879'
ZIP_SHA='ffbdb3b3a2c2d6104c650832445784cc65e2755d94260a507c1000f01d5796a0'
HELPER='e850-reference-wlan-runtime.py'; HELPER_SHA='5c528e1a62d352a51eb3665592d24c1ebb45478ddc06edc0925272aff27cceb7'
BOOT='e02403b6-bde4-44c9-9d64-5fa7f5f58403'; FAILED='/run/'+OLD+'-wlan'; RX='/run/'+OLD+'-rx'
SOURCE='f18039f951287927df612a50420e60f87fcec0977698ad39132d871ff34e3d95'
PREFIX=[158978,'f38b424adc70be633523d673dde92d454fdeb4259f0ac11d1fc21a1049168a35']
LOG=[2046,'2f27fb501ac8e41b0248bea7872ad2f2d42de06dc0e7c8b1ef737e91fbac5365']
DELTA=[4798,'023d5000d3f97281eb20267a611ac48848ec93fb3480d0e0cdddd0e60950746d']
ENV=[131072,'01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e']
BUNDLE=[2406400,'000cbc5cbad5e4e79f66187c88a836cb13d2830600b9529165cc8d24d172cf21']
MX_SOURCE='a4fc78d06f3c413a284d515272827f2cf87413c95d2dcad023653177c4d31dc8'
FAILED_STATUS={'ActiveState':'failed','SubState':'failed','Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1'}
GOOD={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'}

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+p.name);return b
def load(p,h):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m

def evidence(root):
    p=root/(OLD+'.zip');checked(p,ZIP_SHA)
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None and set(z.namelist())=={'summary.json','delta.kmsg'},'Result CRC/inventory');j=json.loads(z.read('summary.json'));delta=z.read('delta.kmsg')
    t=j['target'];fs=t['files'];need(j['status']=='STOP' and j['unit']==FAILED_STATUS and j['worker_sha256']==SOURCE and j['bundle']==BUNDLE and 'ARMED' in j['phase_seconds'] and t['prefix_ok'] and fs['worker.log']==LOG and fs['kernel.kmsg']==PREFIX and fs['boot1-env.bin']==ENV and fs['delta.kmsg']==DELTA and [len(delta),sha(delta)]==DELTA,'Previous state differs')
    need('RuntimeError: Reference panic-file permissions differ' in t['worker_tail'] and 'REFERENCE_MODULE_LIVE scsc_wlan' in t['worker_tail'] and b'Maxwell Wi-Fi driver loaded successfully' in delta and b'MM_START_IND' not in delta and b'SM_MSG_START_CFM' not in delta,'Previous load boundary differs')
    seq=[int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',delta)];need(seq==list(range(1983,2042)),'Delta continuity differs');return j

def source_proof(work):
    s=checked(work.parent/'vendor-src/drivers/misc/samsung/scsc/mxproc.c',MX_SOURCE).decode()
    lines=[l.strip() for l in s.splitlines() if re.search(r'\bMX_PROCFS_ADD_FILE\s*\([^;]*\bmx_panic\b',l)]
    need(len(lines)==1 and re.fullmatch(r'MX_PROCFS_ADD_FILE\(mxproc, mx_panic, parent, S_IRUSR \| S_IWUSR\);',lines[0]),'Reference 0600 creation source not established')
    return True

# New worker executes the verified prior definitions, without executing its old
# entrypoint. Preserve the monitor, exact boot, staged files and env checks.
# Only the new independent CPU measurements and resume phase execute.
TARGET=r'''
import hashlib,json,os,re,stat,subprocess,sys,time
from pathlib import Path as Path
failed=Path(FAILED);p=failed/'network-worker.py'
def require(v,m):
    if not v:raise RuntimeError(m)
def fingerprint(p):
    require(p.is_file() and not p.is_symlink(),'Unsafe prior evidence '+str(p));b=p.read_bytes();return [len(b),hashlib.sha256(b).hexdigest()]
require(failed.is_dir() and not failed.is_symlink(),'Previous stage absent')
require(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==BOOT,'Boot changed')
for n,v in [('worker.log',LOG),('kernel.kmsg',PREFIX),('delta.kmsg',DELTA),('boot1-env.bin',ENV)]:require(fingerprint(failed/n)==v,'Previous evidence changed '+n)
require(fingerprint(p)[1]==SOURCE,'Previous worker changed')
require(not (failed/'network-result.json').exists() and (failed/'arm').read_bytes()==b'NETWORK_ARM_ONCE\n','Previous boundary differs')
st=subprocess.check_output(['systemctl','show',failed.name+'.service','-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainCode','-p','ExecMainStatus'],text=True,timeout=8)
require(dict(x.split('=',1) for x in st.splitlines())==FAILED_STATUS,'Previous unit not terminal failed')
raw=p.read_text();anchor='\nstate();mon=Monitor()';require(raw.count(anchor)==1,'Old worker entrypoint differs')
# Execute only definitions with new __file__, retaining previously checked globals.
exec(compile(raw.split(anchor,1)[0],str(p),'exec'),globals())
# Prior definitions reset PREFIX_ID to the GUI endpoint; use actual WLAN STOP.
PREFIX_ID=list(RESUME_PREFIX);_new_offset=PREFIX_ID[0]

def panic_metadata():
    # Directory enumeration/stat ONLY. Never open, read, cat, or write mx_panic.
    roots=[P('/proc/driver'),P('/proc')];found={};seen=set();todo=[(x,0) for x in roots]
    while todo:
        root,depth=todo.pop()
        if root in seen:continue
        seen.add(root)
        for x in root.iterdir():
            if x.name=='mx_panic' and depth:
                st=x.lstat();found[str(x)]={'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'regular':stat.S_ISREG(st.st_mode)}
            elif depth<3 and re.match(r'^(?:mxman|mxproc|scsc|wlbt)',x.name,re.I):
                st=x.lstat()
                if stat.S_ISDIR(st.st_mode):todo.append((x,depth+1))
        need(len(seen)<=64,'Unexpected proc directory count')
    return found

def panic_status(rows):
    if not rows:return 'ABSENT'
    if any(v!={'mode':384,'uid':0,'regular':True} for v in rows.values()):return 'UNSAFE'
    return 'PASS' if len(rows)==1 else 'AMBIGUOUS'

def devfreq_snapshot():
    return {p.name:{n:read(p/n) for n in ('cur_freq','min_freq','max_freq','governor') if (p/n).is_file()} for p in P('/sys/class/devfreq').glob('*')}

def cpu_optional(name):
    p=P('/sys/devices/system/cpu/cpufreq')/name;out={}
    for n in ('cpuinfo_cur_freq','stats/time_in_state'):
        if (p/n).is_file():
            try:out[n]=read(p/n)[:2048]
            except OSError:out[n]='UNAVAILABLE'
    return out

def cpu_measure(mon):
    # Same bounded duty cycle as the previously verified CPU worker (8s, 35%).
    # Sample each policy while one child runs on one core, no governor/sysfs writes.
    result={};baseline=freq();before=devfreq_snapshot();start_temp=temps()
    for cpu,name in ((0,'policy0'),(4,'policy4')):
        guard(mon);values=[];hw=set();initial=cpu_optional(name);end=time.monotonic()+12;err=None
        child=subprocess.Popen(['/usr/bin/python3','-I','-c',WORKER,str(cpu)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        while child.poll() is None:
            try:
                guard(mon);values.append(freq()[name][2]);v=cpu_optional(name).get('cpuinfo_cur_freq','')
                if v.isdecimal():hw.add(int(v))
            except Exception as ex:
                if err is None:err=str(ex);print('HOLD '+err+'; awaiting bounded workload exit',flush=True)
            if time.monotonic()>end and err is None:err='CPU workload deadline exceeded';print('HOLD '+err,flush=True)
            time.sleep(.25)
        text=child.communicate()[0].strip();need(err is None and child.returncode==0 and re.fullmatch(str(cpu)+r' [1-9]\d*',text),'CPU workload STOP '+str(err or text));guard(mon)
        final=cpu_optional(name);result[name]={'samples':len(values),'scaling_kHz':sorted(set(values)),'cpuinfo_cur_kHz':sorted(hw),'workload_iterations':int(text.split()[1]),'initial_stats':initial.get('stats/time_in_state','UNAVAILABLE'),'final_stats':final.get('stats/time_in_state','UNAVAILABLE'),'transition_observed':len(set(values))>1}
        pause(mon,.75)
    filejson('dvfs-result.json',{'status':'BOUNDED_CPU_WORKLOAD_COMPLETE','cpu':result,'baseline_kHz':baseline,'devfreq_before':before,'devfreq_after':devfreq_snapshot(),'temperature_before_mC':start_temp,'temperature_after_mC':temps(),'physical_voltage':'NOT_MEASURED','camera_devfreq_under_load':'NOT_TESTED'})
    print('CPU_DVFS_EVIDENCE_COMPLETE',flush=True)

def wlan_resume(mon):
    # All six modules were actually loaded. Do not reinsert them.
    need(all(live(n) for n in WLAN_ORDER) and not live('scsc_bt'),'Loaded wireless state differs');need(P('/sys/class/net/wlan0').is_dir(),'wlan0 absent')
    for n in WLAN_ORDER:module_path(n)
    no_auto_connect();need(int(read('/sys/class/net/wlan0/flags'),16)&1==0,'wlan0 not administratively down; no repeated start')
    files=firmware_package();lib=P('/lib').resolve(strict=True);plan=firmware_plan(P('/vendor/etc/wifi'),lib/'etc/wifi',lib,files);need(not plan[1] and plan[2],'Firmware not retained')
    before=panic_metadata();st=panic_status(before);r={'panic_before':before,'panic_before_status':st,'association':'NOT_RUN','rf_policy':'NOT_VERIFIED','firmware_start':False}
    if st not in ('PASS','ABSENT'):
        r['status']='HOLD_UNEXPECTED_PROC_METADATA';filejson('network-result.json',r);return
    # Absence is not a permission PASS. It can precede firmware initialization.
    # The exact previously built source specifies 0600 and the exact two .ko
    # files/load evidence were verified. Permit one approved startup only, then
    # require actual 0600 before any later association or exposure.
    need(PROVEN_MODE_SOURCE and st in ('PASS','ABSENT'),'0600 source not verified');guard(mon);no_auto_connect();off=log.stat().st_size
    cmd(mon,['ip','link','set','dev','wlan0','up'],30);pause(mon,3)
    after=panic_metadata();r.update(panic_after=after,panic_after_status=panic_status(after))
    _,reg=cmd(mon,['iw','reg','get'],8,report=False);phy=(P('/sys/class/net/wlan0/phy80211')).resolve(strict=True).name;need(re.fullmatch(r'phy[0-9]+',phy),'Unexpected phy')
    _,channels=cmd(mon,['iw','phy',phy,'info'],8,report=False);_,linktext=cmd(mon,['iw','dev','wlan0','link'],8,report=False);need('Not connected.' in linktext,'Unexpected association; preserve')
    (STAGE/'regulatory.txt').write_text(reg);(STAGE/'channels.txt').write_text(channels)
    kernel=log.read_bytes()[off:].decode(errors='replace');r.update(firmware_start=bool(re.search(r'MM_START_IND|SM_MSG_START_CFM',kernel)),regdb_format_warning=bool(re.search(r'Failed to read regdb freq_ranges|Error in reading regulatory|firmware_read.*size too small',kernel,re.I)),wlan0='UP_NOT_CONNECTED')
    r['status']='WLAN_INIT_PASS_POLICY_REVIEW_REQUIRED' if r['firmware_start'] and r['panic_after_status']=='PASS' else 'HOLD_POST_START_PERMISSION_OR_FIRMWARE'
    guard(mon);state();env_after();filejson('network-result.json',r);print(r['status'],flush=True)

state();mon=Monitor()
try:
    mon.drain();need(ident(log)[0]>=PREFIX_ID[0] and hashlib.sha256(log.read_bytes()[:PREFIX_ID[0]]).hexdigest()==PREFIX_ID[1],'Latest actual prefix differs')
    for p,v in STAGED.items():need(P(p).resolve(strict=True)==P(p) and ident(p)==v,'Staged path differs '+p)
    for f in BOOT_FILES:need(ident(f['target_path'])==[f['bytes'],f['sha256']],'Boot file differs')
    for p in ('/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized','/etc/systemd/system/e850-residual-trial.service','/etc/systemd/system/multi-user.target.wants/e850-residual-trial.service'):
        need(not os.path.lexists(p),'Unexpected trial authorization/unit')
    backup();need(ident(STAGE/'boot1-env.bin')==ENV,'Saved environment changed');check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM role differs');need(ident('/var/lib/dpkg/status')[1]==GUI_STATUS,'GUI package state changed');no_package_tasks(mon)
    need(all(live(n) for n in WLAN_ORDER) and not live('scsc_bt'),'Previous load no longer established');need(json.loads((P(RX)/'package-result.json').read_text())=={'boot':BOOT,'files':3,'bundle':BUNDLE,'scope':'STAGED_TMPFS_ONLY'},'Previous stage marker differs')
    # CPU test is independent of a WLAN-specific metadata hold.
    wait_arm(mon);guard(mon);no_package_tasks(mon);cpu_measure(mon)
    guard(mon);state();env_after();wlan_resume(mon);guard(mon);state();env_after()
finally:mon.close()
'''

def worker():
    names=('FAILED','BOOT','SOURCE','PREFIX','LOG','DELTA','ENV','BUNDLE','FAILED_STATUS');v={k:globals()[k] for k in names};v['RESUME_PREFIX']=PREFIX;v['PROVEN_MODE_SOURCE']=True
    s=''.join(k+'='+repr(x)+'\n' for k,x in v.items())+TARGET;compile(s,'platform runtime target','exec');return s.encode()

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL --run');start=time.monotonic();out=P/('e850-platform-runtime-resume-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();report={'status':'STOP','phase_seconds':{}};rc=1
    def phase(n):report['phase_seconds'][n]=round(time.monotonic()-start,2);print(n,flush=True)
    with (out/'session.raw.log').open('xb') as log:
        try:
            evidence(P);h0=load(P/HELPER,HELPER_SHA);source_proof(h0.evidence(P));src=worker();report['worker_sha256']=sha(src)
            dep=h0.load(P/h0.DEP,h0.DEP_SHA);gui=dep.load(P,dep.GUI,dep.GUI_SHA);old=gui.load(P,gui.HELPER,gui.HELPER_SHA);m0=gui.load(P,old.HELPER,old.HELPER_SHA);net=m0.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z;base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
            a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t);need(f.native(m,a,d,expected)==BOOT,'Boot changed');phase('NATIVE_PASS')
            need(ov.confirm('RESUME-PLATFORM','Authorize bounded existing CPU workload and one firmware startup only if previous module, recovery, thermal, idle and proc-mode source checks pass. Keep DC/ACM/FTDI/cooling and physical recovery, HDMI unplugged, Minicom closed. No rescan, association, reboot, mode or governor change.'),'Approval absent')
            stage='/run/'+out.name;unit=out.name+'.service';r15.stage_runner(e,q,stage,src);phase('SMALL_WORKER_STAGED')
            try:
                a0=stage+'/resume-run.py';b0=stage+'/network-worker.py';txt=q(f'test -f {a0} && test ! -e {b0} && mv -n {a0} {b0} && test ! -e {a0} && sha256sum {b0}',30);need(re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',txt)==[sha(src)],'Worker identity differs')
                txt=q(f'systemd-run --unit={unit} --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:{stage}/worker.log --property=StandardError=inherit /usr/bin/python3 -I {b0}; r=$?; echo NETWORK_LAUNCH_RC=$r',45);need(re.findall(r'(?m)^NETWORK_LAUNCH_RC=(\d+)\s*$',txt)==['0'],'Launch failed')
                txt=q(f'for i in $(seq 1 45); do if test -f {stage}/ready; then cat {stage}/ready; break; elif systemctl is-failed --quiet {unit}; then echo PRE_READY_FAILED; break; fi; sleep 1; done',60);need(txt.splitlines().count('NETWORK_READY')==1,'Worker not ready');net.arm(q,stage);phase('ARMED');end=time.monotonic()+180
                while True:
                    st=off.status(q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30));report['unit']=st
                    if off.terminal(st):break
                    need(time.monotonic()<end,'Worker still active; no signal/retry');time.sleep(4)
                phase('TERMINAL')
            finally:
                try:
                    collect=h0.COLLECT.replace("'firmware-plan.json'):","'firmware-plan.json','dvfs-result.json'):");need("'dvfs-result.json'" in collect,'Collector source differs');cmd=e.cmd(collect,stage,str(PREFIX[0]),PREFIX[1]);need(len(cmd.encode())<3500,'Collector length');txt=q(cmd,45);rows=[l[len('REFERENCE_RESULT '):] for l in txt.splitlines() if l.startswith('REFERENCE_RESULT ')];need(len(rows)==1,'Result missing');report['target']=json.loads(rows[0]);fs=report['target']['files']
                    for n in ('dvfs-result.json','delta.kmsg','regulatory.txt','channels.txt'):
                        if n in fs and 0<fs[n][0]<=2*1024*1024:promote.read_file(e,q,stage+'/'+n,out/n,*fs[n])
                except Exception as ex:report['collect_error']=str(ex)
            t=report.get('target',{});need(report.get('unit')==GOOD and t.get('prefix_ok') and t['files'].get('boot1-env.bin')==ENV and (out/'dvfs-result.json').is_file(),'Runtime/CPU acceptance incomplete');r=t.get('result',{});report['status']=r.get('status','STOP');rc=0 if report['status']=='WLAN_INIT_PASS_POLICY_REVIEW_REQUIRED' else 1
        except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);print('STOP:',ex,'; preserve; no retry/reset',flush=True)
    report['total_seconds']=round(time.monotonic()-start,2);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for n in ('summary.json','dvfs-result.json','delta.kmsg','regulatory.txt','channels.txt'):
            if (out/n).is_file():z.write(out/n,n)
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'ZIP CRC')
    print('UPLOAD:',dst,'; retain raw logs locally',flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

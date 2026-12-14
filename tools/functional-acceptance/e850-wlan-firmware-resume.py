#!/usr/bin/env python3
"""Resume only WLAN after the verified pre-READY failure; preserve old paths."""
import hashlib, os, re, stat, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
PREV='e850-recovered-preview-wlan.py'
PREV_SHA='7df7755fb1e054ef26dfe974f04ae29942562054c563b792d7d22ee04d3aa153'
BOOT='79725f8c-3ce3-4883-a7a1-7c0565979e36'
OLD='/run/e850-recovered-preview-wlan-20261214-145412-d3bb5c-wifi'
WORKER_SHA='73be6d3dabd30d32db4494516f516457efeec88bfc94d09c2466a5c7b440ae52'
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()

# Inject into the exact prior target source, not a new driver implementation.
PLAN=r'''
def firmware_plan(dest,link,lib,files):
    # All inputs already validated by firmware_package. No writes here.
    expected={P('/'+n):b for n,b in files.items()}
    dirs={dest}
    for p in expected:
        need(dest in p.parents,'Firmware path outside destination')
        dirs.update(q for q in p.parents if dest in q.parents)
    for p in (dest,link.parent,lib/'firmware'):
        for q in [p]+list(p.parents):
            need(not q.is_symlink() and (not q.exists() or q.is_dir()),'Unsafe directory '+str(q))
    linked=os.path.lexists(link)
    if linked:
        need(link.is_symlink() and dest.is_dir() and link.resolve(strict=True)==dest,'Existing firmware link differs')
    found=set()
    if dest.exists():
        def walk_error(ex):raise ex
        for root,sub,names in os.walk(dest,followlinks=False,onerror=walk_error):
            for n in sub:
                p=P(root)/n;need(p in dirs and not p.is_symlink() and p.is_dir(),'Unexpected firmware directory '+str(p))
            for n in names:
                p=P(root)/n;need(p in expected and stat.S_ISREG(p.lstat().st_mode),'Unexpected firmware file '+str(p))
                b=expected[p];need(ident(p)==[len(b),hashlib.sha256(b).hexdigest()],'Existing firmware differs '+str(p));found.add(p)
    return sorted(str(p) for p in found),sorted(str(p) for p in set(expected)-found),linked

def firmware_apply(mon,dest,link,lib,files,plan):
    need(firmware_plan(dest,link,lib,files)==plan,'Firmware state changed after approval')
    reused,missing,linked=plan
    safe_dir(dest);safe_dir(link.parent);safe_dir(lib/'firmware')
    for n in missing:
        guard(mon);p=P(n);b=files[n[1:]];safe_dir(p.parent)
        with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
        need(ident(p)==[len(b),hashlib.sha256(b).hexdigest()],'Firmware readback '+n)
    if not linked:os.symlink(str(dest),link)
    final=firmware_plan(dest,link,lib,files);need(not final[1] and final[2],'Incomplete firmware closure')
    print('WLBT_FIRMWARE_VERIFIED reused=%d new=%d'%(len(reused),len(missing)),flush=True)
    return len(reused),len(missing)
'''
REPLACE=r'''    dest=P('/vendor/etc/wifi');link=lib/'etc/wifi'
    plan=firmware_plan(dest,link,lib,files)
    filejson('firmware-plan.json',{'reused':plan[0],'missing':plan[1],'link_exists':plan[2]})
    print('WLBT_FIRMWARE_PLAN reused=%d missing=%d'%(len(plan[0]),len(plan[1])),flush=True)
    wait_arm(mon);guard(mon);reused,added=firmware_apply(mon,dest,link,lib,files,plan)
'''
def patch(raw):
    need(len(raw)==39682 and sha(raw)==WORKER_SHA,'Prior actual worker identity differs')
    s=raw.decode();anchor='\ndef wifi_phase(mon):';need(s.count(anchor)==1,'WLAN function boundary')
    s=s.replace(anchor,'\n'+PLAN+anchor,1)
    start="    dest=P('/vendor/etc/wifi');link=lib/'etc/wifi';need(not os.path.lexists(dest) and not os.path.lexists(link),'Firmware destination already exists; no overwrite')"
    end='    for n in WLAN_ORDER:loadone(mon,n)'
    need(s.count(start)==s.count(end)==1,'Firmware block boundary differs')
    a=s.index(start);b=s.index(end,a);s=s[:a]+REPLACE+s[b:]
    anchor="'firmware_files':len(files),";need(s.count(anchor)==1,'Result boundary')
    s=s.replace(anchor,anchor+"'firmware_reused':reused,'firmware_new':added,",1)
    compile(s,'WLAN target','exec');return s.encode()

def failed_evidence(q,stage,unit,dest):
    # Even a pre-READY or running worker must leave evidence. Never signal it.
    cmds={'failure-status.txt':f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',
          'failure-worker.txt':f'if test -f {stage}/worker.log; then tail -c 12000 {stage}/worker.log; else echo ABSENT; fi',
          'failure-plan.txt':f'if test -f {stage}/firmware-plan.json; then tail -c 12000 {stage}/firmware-plan.json; else echo ABSENT; fi',
          'failure-markers.txt':f'for n in ready arm; do if test -f {stage}/$n; then cat {stage}/$n; else echo ABSENT $n; fi; done',
          'failure-journal.txt':f'journalctl -b -u {unit} --no-pager -n 30 -o short-monotonic'}
    for name,cmd in cmds.items():
        try:(dest/name).write_text(q(cmd,45))
        except Exception as ex:(dest/name).write_text('EVIDENCE_UNAVAILABLE '+str(ex))

def session(result,log):
    p=P/PREV;need(p.is_file() and not p.is_symlink(),'Previous controller missing');raw=p.read_bytes();need(sha(raw)==PREV_SHA,'Previous controller differs')
    prev=types.ModuleType('previous');prev.__file__=str(p);exec(compile(raw,str(p),'exec'),prev.__dict__)
    net=prev.load_net();power=net.load(net.POWER_HELPER,net.POWER_HELPER_SHA)
    b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t)
    need(f.native(m,a,d,expected)==BOOT,'Boot changed; no resume')
    unit=OLD.rsplit('/',1)[1]+'.service';st=off.status(q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30));need(st=={'ActiveState':'failed','SubState':'failed','Result':'exit-code','ExecMainCode':'1','ExecMainStatus':'1'},'Old worker not terminal failed')
    rows=q(f'test ! -e {OLD}/ready && test ! -e {OLD}/arm && test ! -e {OLD}/ready.tmp && test ! -e {OLD}/arm.tmp && echo OLD_UNARMED',30);need('OLD_UNARMED' in rows.splitlines(),'Old arm state differs')
    raw=promote.read_file(e,q,OLD+'/network-worker.py',result/'prior-worker.py',39682,WORKER_SHA);src=patch(raw)
    # Old target source contains exact live boot, saved state, module and log prefix checks.
    net.BOOT=BOOT
    need(ov.confirm('WIFI-SCAN','Authorize only matching existing firmware reuse and exclusive creation of missing verified package files, reviewed WLAN modules and one passive scan. Keep ACM/DC/cooling/physical recovery. No overwrite, USB role change, reboot, BT or association.'),'WLAN approval absent')
    stage='/run/'+result.name;unit=result.name+'.service';dest=result/'wifi';dest.mkdir();net.jwrite(dest/'plan.json',{'source':sha(src),'prior_source':WORKER_SHA,'boot':BOOT})
    try:
        r15.stage_runner(e,q,stage,src);net.launch(q,stage,unit,src);net.arm(q,stage)
        end=time.monotonic()+210
        while time.monotonic()<end:
            st=off.status(q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30))
            if off.terminal(st):break
            time.sleep(5)
        rep=net.collect(q,promote,e,off,stage,unit,dest,env,'WLAN_SCAN_PHASE_COMPLETE');k=(dest/'kernel.kmsg').read_bytes();base.records(k)
        need(rep.get('boot')==BOOT and f.native(m,a,d,expected)==BOOT,'Boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d);net.note('WLAN RESULT '+str(rep))
    except (Exception,KeyboardInterrupt):
        failed_evidence(q,stage,unit,dest);raise

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run')
    out=P/('e850-wlan-firmware-resume-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();rc=0
    with (out/'session.log').open('xb') as log:
        try:session(out,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; keep ACM; no retry/reset';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file() and not p.is_symlink():z.write(p,p.relative_to(out).as_posix())
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD: '+str(dst),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

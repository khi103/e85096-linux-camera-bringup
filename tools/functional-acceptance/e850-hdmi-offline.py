#!/usr/bin/env python3
"""One approved HDMI pattern with ACM disconnected during the display phase.
Run on ordinary WSL. Existing guarded HDMI code, no reboot, mode/boot changes,
serial console enablement, module load, or persistent configuration writes.
The transient systemd worker runs on the board, not on the disconnected ACM.
"""
import base64,gzip,hashlib,json,os,re,sys,time,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OLD_SHA='027e2ddebd502740cc49b6c026ac899393ce10368c144ed04a2b29e92a78e14f'
READY='HDMI_OFFLINE_READY'
ARM='HDMI_OFFLINE_ARM_ONCE'
DELAY=45
HOLD=20
WAIT=85

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def note(s):print(s,flush=True)
def old():
    b=gzip.decompress(base64.b64decode(OLD_GZ,validate=True));need(len(b)==11075 and sha(b)==OLD_SHA,'Embedded HDMI source differs')
    h=types.ModuleType('hdmi_original');h.__file__='<exact original HDMI controller>';exec(compile(b,h.__file__,'exec'),h.__dict__);return h

SWAP=r'''
def await_swap(mon):
    # The full saved profile, staged identities, thermal and log guards ran
    # before readiness. This phase does not require a tty or a host connection.
    ready=STAGE/'ready';arm=STAGE/'arm'
    with (STAGE/'ready.tmp').open('x') as f:f.write('HDMI_OFFLINE_READY\n')
    os.link(STAGE/'ready.tmp',ready)
    end=time.monotonic()+120
    while not arm.is_file():
        need(time.monotonic()<end,'No arm token; display not modified');mon.drain();temps();time.sleep(.25)
    need(not arm.is_symlink() and arm.read_bytes()==b'HDMI_OFFLINE_ARM_ONCE\n','Bad arm token; display not modified')
    print('HDMI_OFFLINE_ARMED; cable swap window 45 seconds',flush=True)
    end=time.monotonic()+45
    while time.monotonic()<end:mon.drain();temps();time.sleep(.25)
    state();mon.drain()
    print('HDMI_OFFLINE_SWAP_WINDOW_COMPLETE',flush=True)
'''

def worker_source(h,f,promote,base,expected,mf,required,manifest,prof,k):
    s=h.target(f,promote,base,expected,mf,required,manifest,prof,k).decode()
    s=f.once(s,'\nstate();mon=Monitor()','\n'+SWAP+'\nstate();mon=Monitor()')
    s=f.once(s,'    result=display(mon)','    await_swap(mon)\n    result=display(mon)')
    compile(s,'HDMI detached target','exec');return s.encode()

def names(result):
    need(re.fullmatch(r'e850-hdmi-offline-[0-9]{8}-[0-9]{6}-[0-9a-f]{6}',result.name) is not None,'Invalid result directory')
    return '/run/'+result.name,result.name+'.service'

def launch(q,stage,unit,src):
    # stage_runner has already verified the compressed and expanded source.
    # Move the uniquely staged script to a descriptive name, never overwrite.
    s=stage+'/resume-run.py';w=stage+'/hdmi-worker.py'
    cmd=f'test -f {s} && test ! -e {w} && mv -n {s} {w} && test ! -e {s} && sha256sum {w}'
    out=q(cmd,45);need(re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',out)==[sha(src)],'Worker identity differs')
    out=q(f'systemd-run --unit={unit} --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:{stage}/worker.log --property=StandardError=inherit /usr/bin/python3 -I {w}; r=$?; echo HDMI_LAUNCH_RC=$r',45)
    need(re.findall(r'(?m)^HDMI_LAUNCH_RC=(\d+)\s*$',out)==['0'],'Detached launch failed; no retry')
    out=q(f'for i in $(seq 1 45); do if test -f {stage}/ready; then cat {stage}/ready; break; fi; sleep 1; done',60)
    need(out.splitlines().count(READY)==1,'Worker not ready; no arm or display')

def arm(q,stage):
    # Atomic, non-overwriting publication; no partial arm token observed.
    cmd=f'( umask 077; set -C; printf "%s\\n" {ARM} > {stage}/arm.tmp ) && ln {stage}/arm.tmp {stage}/arm && cat {stage}/arm'
    out=q(cmd,30);need(out.splitlines().count(ARM)==1,'Arm acknowledgement missing; may be armed, observe before reconnecting')

def collect_file(q,promote,e,stage,result,name,required=True):
    need(name in ('worker.log','kernel.kmsg','boot1-env.bin'),'Invalid evidence member')
    remote=stage+'/'+name;out=q(f'if test -f {remote}; then stat -c %s {remote}; sha256sum {remote}; else echo HDMI_FILE_ABSENT; fi',30)
    if re.findall(r'(?m)^HDMI_FILE_ABSENT\s*$',out):
        need(not required,'Missing '+name);return None
    n=re.findall(r'(?m)^(\d+)\s*$',out);h=re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',out)
    need(len(n)==len(h)==1,'Evidence metadata '+name);n=int(n[0]);need(0<=n<=8*1024*1024,'Evidence size '+name)
    if n==0:
        need(h[0]==sha(b''),'Empty file SHA mismatch');(result/name).write_bytes(b'');return b''
    return promote.read_file(e,q,remote,result/name,n,h[0])

def status(out):
    keys=('ActiveState','SubState','Result','ExecMainCode','ExecMainStatus')
    d={}
    for l in out.splitlines():
        k,sep,v=l.strip().partition('=')
        if sep and k in keys:need(k not in d,'Duplicate unit property');d[k]=v
    need(set(d)==set(keys),'Missing unit properties');return d

def terminal(d):
    return d['ActiveState'] in ('active','failed','inactive') and d['SubState'] in ('exited','failed','dead')

def session(result,log):
    h=old();ov=h.load(P/h.OV,h.OV_SHA);live=h.load(P/h.LIVE,h.LIVE_SHA);f,ctx=ov.context();z,promote,ins,x,mf,new,env=ctx
    t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
    k=h.previous(h.checked(P/h.PRIOR,h.PRIOR_SHA,4*1024*1024),expected)
    source=(live.BASE/'vendor-src').resolve(strict=True);contract=live.fb_source(live.checked(source/live.DPU/'decon_core.c',live.FB_CORE_SHA),live.checked(source/live.DPU/'decon_dsi.c',live.FB_DSI_SHA),live.checked(live.BASE/'build/.config',live.CFG_SHA))
    code=worker_source(h,f,promote,base,expected,mf,required,manifest,prof,k);a.LOG=log;q=lambda c,t=45:m.query(a,c,t)
    need(ov.confirm('HDMI-OFFLINE','USB ACM connected, HDMI cable initially removed, independent board power, FTDI connected, Minicom closed, cooling and physical recovery available. Authorize one detached 20-second RGB test after a 45-second cable swap window; no reboot or mode change.'),'HDMI approval absent')
    a.host_guard();r20.uart_preflight(ctl,a);need(f.native(m,a,d,expected)==h.BOOT,'Restored boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    stage,unit=names(result);(result/'worker-plan.json').write_text(json.dumps({'stage':stage,'unit':unit,'boot':h.BOOT,'source_sha256':sha(code),'swap_seconds':DELAY,'hold_seconds':HOLD,'host_wait_seconds':WAIT},indent=2)+'\n');r15.stage_runner(e,q,stage,code);launch(q,stage,unit,code)
    # Do not make any serial request once arm has been sent until the operator
    # reconnects. If the acknowledgement fails, the authorized worker may run.
    try:arm(q,stage)
    except (Exception,KeyboardInterrupt):
        note('ARM STATUS UNKNOWN: leave power on, do not retry; wait at least 85 seconds, then reconnect ACM.');raise
    note('NOW remove USB ACM, connect HDMI, select monitor input. Keep board power and FTDI connected.')
    note('Watch the screen: RGB bars should appear after about 45 seconds and remain for 20 seconds. Do not reconnect USB yet.')
    end=time.monotonic()+WAIT
    while time.monotonic()<end:
        left=int(end-time.monotonic()+.999);note(f'Cable swap / observation window: {left}s remaining');time.sleep(min(10,max(0,end-time.monotonic())))
    obs=input('Monitor observation RGB / BLACK / NO-SIGNAL / OTHER / NOT-SEEN: ').strip().upper()
    if obs not in ('RGB','BLACK','NO-SIGNAL','OTHER','NOT-SEEN'):obs='NOT-SEEN'
    (result/'operator-observation.json').write_text(json.dumps({'operator_observation':obs})+'\n')
    note('Remove HDMI, reconnect USB ACM to the original port; keep independent power ON.')
    need(input('Type ACM-READY only when USB ACM is reconnected and enumerated: ').strip()=='ACM-READY','ACM reconnection not confirmed; preserve target evidence')
    # Read the exact boot identity before collecting. A failure of the worker
    # must not prevent collecting its log; run the full state guard on success.
    out=q('cat /proc/sys/kernel/random/boot_id',30);need(re.findall(r'(?m)^([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\s*$',out)==[h.BOOT],'Boot changed; no repeat')
    out=q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30);(result/'unit-status.txt').write_text(out);st=status(out)
    need(terminal(st),'Worker still running or unknown; do not stop or retry; preserve target evidence')
    ok=st=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'}
    worker=collect_file(q,promote,e,stage,result,'worker.log',required=ok);raw=collect_file(q,promote,e,stage,result,'kernel.kmsg',required=ok);saved_env=collect_file(q,promote,e,stage,result,'boot1-env.bin',required=ok)
    need(ok,'Detached HDMI worker STOP; see unit status and worker log; no retry')
    need(worker is not None and raw is not None and saved_env==env,'Missing evidence or saved env differs')
    text=worker.decode('utf-8',errors='strict');rows=re.findall(r'(?m)^HDMI_RESULT (.+)$',text)
    need(len(rows)==1 and text.splitlines().count('HDMI_OFFLINE_SWAP_WINDOW_COMPLETE')==1 and text.splitlines().count('HDMI_FRAMEBUFFER_PHASE_PASS; operator observation required')==1,'Display completion not established')
    rj=json.loads(rows[0]);need(rj['memory_readback']=='PASS' and rj['hold_seconds']==HOLD and rj['original_sha256']==rj['restored_sha256'],'Framebuffer restore proof missing')
    need(raw.startswith(k),'Restored startup prefix changed');base.records(raw);need(f.native(m,a,d,expected)==h.BOOT,'Saved state changed after cable swap');ctl.samples(m,a,d);ctl.faults(m,a,d)
    rj.update({'source_contract':contract,'operator_observation':obs,'physical_hdmi':'PASS' if obs=='RGB' else 'NOT_ESTABLISHED','unit_status':st});(result/'hdmi-result.json').write_text(json.dumps(rj,indent=2,sort_keys=True)+'\n')
    note('HDMI_OFFLINE_HOST_VERIFIED; physical '+rj['physical_hdmi'])

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run only');result=P/('e850-hdmi-offline-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve state, no retry/reboot';note(msg);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as zz:
        for p in sorted(result.iterdir()):
            if p.is_file() and not p.is_symlink():zz.write(p,p.name)
    note('UPLOAD ONLY '+str(out));return rc

OLD_GZ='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'

if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

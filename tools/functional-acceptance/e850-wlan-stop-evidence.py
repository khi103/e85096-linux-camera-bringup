#!/usr/bin/env python3
"""Recover the existing WLAN pre-READY failure evidence. Read-only target I/O."""
import hashlib, os, re, sys, time, types, zipfile
from pathlib import Path

P = Path('/mnt/c/Users/Public')
PREV = 'e850-recovered-preview-wlan.py'
PREV_SHA = '7df7755fb1e054ef26dfe974f04ae29942562054c563b792d7d22ee04d3aa153'
BOOT = '79725f8c-3ce3-4883-a7a1-7c0565979e36'
STAGE = '/run/e850-recovered-preview-wlan-20261214-145412-d3bb5c-wifi'
UNIT = STAGE.rsplit('/',1)[1] + '.service'
WORKER_SHA = '73be6d3dabd30d32db4494516f516457efeec88bfc94d09c2466a5c7b440ae52'

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def collect(q, out):
    def query(name, cmd):
        text = q(cmd, 45)
        (out/name).write_text(text, encoding='utf-8')
        return text.splitlines()

    rows = query('boot.txt', 'cat /proc/sys/kernel/random/boot_id')
    need(BOOT in rows, 'Boot changed or unknown; old /run evidence cannot be attributed')
    rows = query('worker-identity.txt', f'sha256sum {STAGE}/network-worker.py')
    need(any(re.fullmatch(WORKER_SHA + r'\s+' + re.escape(STAGE+'/network-worker.py'), row) for row in rows),
         'Existing worker identity changed or unavailable')
    query('unit-status.txt', f'systemctl show {UNIT} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus')
    query('worker-state.txt',
          f'for n in ready ready.tmp arm arm.tmp worker.log kernel.kmsg network-result.json; do '
          f'if test -e {STAGE}/"$n"; then stat -c "%n %s" {STAGE}/"$n"; else echo ABSENT "$n"; fi; done; '
          'for p in /vendor/etc/wifi /lib/etc/wifi /sys/class/net/wlan0; do '
          'if test -e "$p" || test -L "$p"; then ls -ld "$p"; else echo ABSENT "$p"; fi; done; '
          'grep -E "^scsc_" /proc/modules || true')
    query('worker-log.txt', f'if test -f {STAGE}/worker.log; then tail -c 12000 {STAGE}/worker.log; else echo WORKER_LOG_ABSENT; fi')
    query('unit-journal.txt', f'journalctl -b -u {UNIT} --no-pager -n 40 -o short-monotonic')
    query('final-status.txt', f'systemctl show {UNIT} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus')
    rows = query('final-boot.txt', 'cat /proc/sys/kernel/random/boot_id')
    need(BOOT in rows, 'Boot changed during readback')
    print('WLAN_EXISTING_EVIDENCE_COLLECTED; not functional PASS', flush=True)

def session(out, log):
    p = P/PREV
    need(p.is_file() and not p.is_symlink(), 'Previous controller missing')
    data = p.read_bytes()
    need(hashlib.sha256(data).hexdigest()==PREV_SHA, 'Previous controller identity changed')
    prev = types.ModuleType('previous')
    prev.__file__ = str(p)
    exec(compile(data, str(p), 'exec'), prev.__dict__)
    net = prev.load_net()
    power = net.load(net.POWER_HELPER, net.POWER_HELPER_SHA)
    b,off,h,ov,f,ctx,oldk,ops = power.context()
    z,promote,ins,x,mf,new,env = ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required = x
    a.LOG = log
    a.host_guard()
    r20.uart_preflight(ctl,a)
    collect(lambda c,t=45:m.query(a,c,t), out)

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'], 'Ordinary WSL user --run')
    out = P/('e850-wlan-stop-evidence-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex())
    out.mkdir()
    rc = 0
    with (out/'session.log').open('xb') as log:
        try:
            session(out,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg = 'STOP: '+str(ex)+'; keep ACM; no arm/retry/reset'
            print(msg,flush=True)
            log.write((msg+'\n').encode())
            rc = 1
    dst = out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as archive:
        for p in sorted(out.iterdir()):
            if p.is_file() and not p.is_symlink():
                archive.write(p,p.name)
    with zipfile.ZipFile(dst) as archive:
        need(archive.testzip() is None,'Result CRC')
    print('UPLOAD: '+str(dst),flush=True)
    return rc

if __name__=='__main__':
    try:
        sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:
        print('STOP:',ex,flush=True)
        sys.exit(1)

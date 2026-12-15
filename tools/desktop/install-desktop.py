#!/usr/bin/env python3
"""Deploy the headless desktop to the current board's volatile systemd tree."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import runpy
import secrets
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
FA = HERE.parent / 'functional-acceptance'
FIELDS = r'DESKTOP=[A-Za-z0-9 _.:/-]{1,128}|WLAN_IDLE_[A-Za-z0-9 _-]{1,110}'


def checked(path, sha):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise RuntimeError('Changed input ' + path.name)
    return data


def prior(name, sha):
    path = FA / ('e850-' + name + '.py')
    checked(path, sha)
    return runpy.run_path(str(path))


TARGET = r'''
import pwd, socket, time
P = Path

def write_new(path, raw):
    with path.open('xb') as f:
        f.write(raw)
        os.fchmod(f.fileno(), 0o644)
    need(path.read_bytes() == raw, 'readback mismatch')

def deploy():
    need(digest(P('/proc/sys/kernel/random/boot_id').read_bytes().strip()) == BOOT, 'boot changed')
    need(out('findmnt','-rn','-o','SOURCE,FSTYPE','/') == '/dev/mmcblk0p24 ext4', 'root differs')
    need(out('systemctl','is-active','e850-platform.service') == 'active', 'platform inactive')
    need(out('findmnt','-rn','-o','FSTYPE','/run') == 'tmpfs', 'run differs')
    raw = P('/usr/local/libexec/e850-wlan-boot.py').read_bytes()
    need(digest(raw) == WORKER, 'monitor identity')
    ns = {'__name__':'desktop_guards'}
    exec(compile(raw, 'guards', 'exec'), ns)
    need(ns['read']('/sys/devices/system/cpu/online') == '0-7', 'online CPUs')
    users = [u for u in pwd.getpwall() if 1000 <= u.pw_uid < 60000]
    need(len(users) == 1 and users[0].pw_gid != 0, 'choose nonroot user')
    u = users[0]
    need(re.fullmatch('[a-z_][a-z0-9_-]{0,31}', u.pw_name) and
         u.pw_shell in ('/bin/sh','/bin/bash','/usr/bin/bash','/usr/bin/sh'), 'login shell')
    name = 'e850-desktop@' + u.pw_name + '.service'
    home = P('/run/e850-desktop-' + u.pw_name)
    unit = P('/run/systemd/system') / name
    script = P('/run/e850-desktop-' + TOKEN + '.py')
    query = subprocess.run(['systemctl','show','-p','LoadState','--value',name],
                           stdout=subprocess.PIPE, text=True, timeout=5)
    need(query.returncode in (0,4) and query.stdout.strip() == 'not-found' and
         not os.path.lexists(home) and not listeners(15990), 'existing desktop')
    need(unit.parent.resolve() == unit.parent and unit.parent.stat().st_uid == 0 and
         not unit.parent.stat().st_mode & 0o022, 'unit directory')
    monitor, begin = current_kernel(ns, 2181)
    def check():
        monitor.drain()
        ns['temperature']()
    def command(*args):
        return ns['command'](list(args), monitor, timeout=10)
    print('DESKTOP=KMSG %d %d %d' % (begin, monitor.last, monitor.review_count), flush=True)
    try:
        idle(monitor, ns['temperature'])
        check()
        write_new(script, APP)
        try:
            write_new(unit, UNIT.replace(b'/usr/local/libexec/e850-desktop.py', bytes(script))
                      + b'\n[Service]\nRuntimeMaxSec=45\n')
            try:
                command('systemctl','daemon-reload')
                need(out('systemctl','show','-p','FragmentPath','--value',name) == str(unit)
                     and not out('systemctl','show','-p','DropInPaths','--value',name), 'unit override')
                check()
                try:
                    command('systemctl','start',name)
                    check()
                    need(local_only(listeners(15990)), 'listener scope')
                    with socket.create_connection(('127.0.0.1',15990),timeout=2) as sock:
                        version, methods = rfb_probe(sock)
                        need(methods == [2], 'unexpected authentication')
                    print('DESKTOP=LOCAL_VNCAUTH ' + version, flush=True)
                    env = dict(HOME=str(home), PATH='/usr/bin:/bin', DISPLAY=':90',
                               XAUTHORITY=str(home/'Xauthority'), XDG_RUNTIME_DIR=str(home))
                    pid = int(out('systemctl','show','--value','-p','MainPID',name))
                    need(pid > 1 and P('/proc',str(pid)).stat().st_uid == u.pw_uid, 'service uid')
                    # Join only this unit's PrivateTmp for the existing X11/Tk client.
                    client = ['nsenter','-t',str(pid),'-m','--','setpriv','--reuid',str(u.pw_uid),
                              '--regid',str(u.pw_gid),'--clear-groups','--no-new-privs','/usr/bin/python3','-I','-c',TK_CODE]
                    reply = subprocess.check_output(client, env=env, text=True, timeout=5)
                    need('TK_WINDOW_MAPPED WM_PRESENT' in reply.splitlines(), 'WM not ready')
                    check()
                    need(local_only(listeners(15990)) and out('systemctl','is-active',name)=='active','desktop lost')
                    print('DESKTOP=NONROOT_WM_WINDOW', flush=True)
                finally:
                    subprocess.run(['systemctl','stop',name],check=True,timeout=10)
            finally:
                unit.unlink()
                subprocess.run(['systemctl','daemon-reload'],check=True,timeout=10)
        finally:
            script.unlink()
        check()
        need(not listeners(15990) and not os.path.lexists(home) and not os.path.lexists(unit), 'cleanup')
        print('DESKTOP=CLEAN %d' % monitor.last,flush=True)
    finally:
        monitor.close()

try:
    deploy()
except Exception as exc:
    reason = str(exc) if type(exc) is RuntimeError else type(exc).__name__
    print('DESKTOP=HOLD ' + re.sub('[^a-zA-Z0-9 _.:/-]', '_',reason)[:96],flush=True)
    sys.exit(1)
'''


def plan():
    wlan = prior('wifi-boot-fault','35354fc4c16e8b9574ea31db74a94cd0e38110350cc43d2930935a5b86d5de29')
    idle = prior('wifi-boot-apply-resume','65afd081073e45e95f6a77230574459312d2f2cee81ebebd5267023fc5c2f738')
    gui = prior('gui-functional','4f9feb397f4bf705a929b40d6d52d84865ee793725373d9146fb24939fb8e201')
    app = checked(HERE/'e850-desktop.py','c778eb336053ccc6dad3c9cbc1b7dde790b75da3921f45565ab6202736d6a50f')
    unit = checked(HERE/'e850-desktop@.service','68d9199cf9371eff15fc5ede42d979846bd3c3c94d460bf358ed09485cbd982d')
    helper, pre, port, boot, _ = wlan['context']()
    token = secrets.token_hex(6)
    stage = '/run/e850-desktop-stage-' + token
    common = wlan['REPAIR_TARGET'].split('def replace_worker(')[0]
    runtime = gui['RUNTIME']
    probes = runtime[runtime.index('def listeners('):runtime.index('def gui_trial(')]
    content = (f"BOOT={boot!r}\nTOKEN={token!r}\nAPP={app!r}\nUNIT={unit!r}\nWORKER={wlan['CORRECTED_SHA']!r}\n"
               + common + idle['IDLE'] + '\n' + probes + TARGET).encode()
    compile(content, 'desktop deploy', 'exec')
    lines, marks, sha = pre.plan(content, stage, token, port.BOOT, port.RELEASE)
    old = f'test "$(cat /proc/sys/kernel/random/boot_id)" = {port.BOOT}'
    if lines[0].count(old) != 1 or ' --check && ' not in lines[-1]:
        raise RuntimeError('transfer contract differs')
    identity = fr"""test "$(tr -d '\n' </proc/sys/kernel/random/boot_id | sha256sum | cut -d' ' -f1)" = {boot}"""
    lines[0] = lines[0].replace(old, identity)
    lines[-1] = f"""( umask 077; python3 -I {stage}/provision.py ); printf '\\n%s %s\\n' {marks[-1]} "$?" """
    for line in lines:
        if len(line.encode('ascii')) > 1000 or '\n' in line:
            raise RuntimeError('line length')
        subprocess.run(['bash','-n','-c',line],check=True)
    return wlan, helper, pre, port, token, lines, marks, sha


def main():
    if sys.argv[1:] != ['--runtime']:
        raise SystemExit('Usage: install-desktop.py --runtime')
    wlan, helper, pre, port, token, lines, marks, sha = plan()
    result = {'status':'HOLD', 'payload_sha256':sha}
    try:
        rc, out, count = wlan['invoke'](helper,pre,port,lines,marks,FIELDS,token,45000)
        parsed = pre.parse(rc,out,count)
        rows = out.decode('ascii',errors='replace').splitlines()
        evidence = [row for row in rows if re.fullmatch(FIELDS,row)]
        result.update(steps=parsed['steps'],powershell_rc=rc,evidence=evidence)
        if (rc == 0 and parsed['steps'] == [(i,0) for i in range(count)]
                and rows.count('PHASE=COMPLETE') == 1 and len(evidence) >= 4
                and evidence[-3:-1] == ['DESKTOP=LOCAL_VNCAUTH RFB 003.008','DESKTOP=NONROOT_WM_WINDOW']
                and re.fullmatch('DESKTOP=CLEAN [0-9]+',evidence[-1])):
            result['status'] = 'RUNTIME_DESKTOP_PASS'
    except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
        result['error'] = type(exc).__name__
    path = port.PUBLIC / ('e850-desktop-' + datetime.now().strftime('%Y%m%d-%H%M%S-') + token + '.zip')
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json',json.dumps(result,indent=2))
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('archive CRC')
    print(result, path.name, path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest())
    return int(result['status'] != 'RUNTIME_DESKTOP_PASS')


if __name__ == '__main__':
    sys.exit(main())

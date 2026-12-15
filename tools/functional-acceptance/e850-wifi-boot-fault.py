#!/usr/bin/env python3
"""Collect only the actual WLAN boot stop record and adjacent kernel records."""

import base64
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import types
import zipfile


HELPER = 'e850-wifi-cold-observe.py'
HELPER_SHA = 'b055715b096b0b7ac21da3a051e80e1769413d5dd859b2ecccc557e561db3c66'
EVIDENCE = 'e850-wifi-cold-observe-20261215-135556-da849f9fa24d.zip'
EVIDENCE_SHA = 'a9de42c3abd0a7dd415e76b7153bc607552fe72a8ea5f9a5adc821911a1c30ba'
FAULT_EVIDENCE = 'e850-wifi-boot-fault-20261215-135815-f4609d0f5f7c.zip'
FAULT_SHA = '36aa85d35002e1efff2f234a5bb8a520ee2a575596c98e5e0982ed721b0e4627'
REPAIR_STOP = 'e850-wifi-boot-fault-20261215-140717-d62b88cc7a5d.zip'
REPAIR_STOP_SHA = 'c68034b2ab58129984be020b4cd1671384d2bf9ce019878ce27a15a85f957e41'
LIVE_READY = 'e850-wifi-boot-fault-20261215-140845-bc2e0b75f910.zip'
LIVE_READY_SHA = 'daa09103a96a05d569c411d1c31092c5658b4e6a44fac80b3b0a825439cee580'
ORIGINAL_SHA = 'cb142503bc665c18335f066397b3384eb43bdb9734eef52265cf745c6ae380a7'
PATCH_SHA = '2b001df4a0aded3e9c222f141902de0f4e60f801a3a7d4889c867328533b46b1'
CORRECTED_SHA = '454de00a5ec426ca2b1627f97cc5293ca016df8df95ad0cf53f1f9f5bbbc47eb'
RECORD = r'KREC=([0-9]+):([0-7]):([0-9]+):([A-Za-z0-9+/=]{4,448})'
MODULE = r'KMODULE=scsc_(?:log_collection|logring|platform_mif|mx|wifilogger|wlan) [A-Za-z]+'
REPAIR_FIELDS = (r'WLAN_REPAIR=(?:UPDATED|HOLD [a-zA-Z0-9 ._:-]{1,100})|'
                 r'WLAN_LIVE=(?:UP|DOWN):(?:UNASSOCIATED|REVIEW)|WLAN_KMSG_AVAILABLE=[0-9]+:[0-9]+:[0-9]+')
ASSOC_FIELDS = (r'WLAN_CURRENT=(?:STARTED|EAP_DHCP_PASS|HOLD [a-zA-Z0-9 ._:-]{1,100})|'
                r'WLAN_CURRENT_IP=[0-9.]{7,15}/[0-9]{1,2}')
TARGET = '''import base64,os,sys,time
n=int(sys.argv[1]); p=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
os.lseek(p,0,0); end=time.monotonic()+3
while time.monotonic()<end:
 try: r=os.read(p,65536)
 except BlockingIOError: break
 h,b=r.split(b';',1); level,i,t=map(int,h.split(b',')[:3])
 if n-4<=i<=n+4:
  print(f'KREC={i}:{level%8}:{t}:'+base64.b64encode(b[:330]).decode())
 if i>=n+4: break
os.close(p)
for l in open('/proc/modules'):
 a=l.split()
 if a[0] in ('scsc_log_collection','scsc_logring','scsc_platform_mif','scsc_mx','scsc_wifilogger','scsc_wlan'):
  print('KMODULE='+a[0]+' '+a[4])
'''
REPAIR_TARGET = '''import hashlib,os,re,stat,subprocess,sys,tempfile
from pathlib import Path

def need(ok, reason):
 if not ok: raise RuntimeError(reason)

def out(*args):
 return subprocess.check_output(args, text=True, timeout=5).strip()

def digest(raw):
 return hashlib.sha256(raw).hexdigest()

def sync_directory(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
 try: os.fsync(fd)
 finally: os.close(fd)

def current_kernel(ns, overlap=None):
 m=ns['KernelMonitor']()
 try:
  first=re.match(rb'^[0-9]+,([0-9]+),[0-9]+,[^;]+;',os.read(m.fd,65536))
  need(first is not None,'retained kernel record format')
  begin=int(first[1])
  os.lseek(m.fd,0,os.SEEK_SET)
  m.last=begin-1
  m.drain()
  need(m.last>=begin,'retained kernel records missing')
  need(overlap is None or begin<=overlap<=m.last,'current kernel overlap absent')
  return m,begin
 except BaseException:
  m.close()
  raise

def replace_worker(path, old, candidate, token):
 backup=path.with_name(path.name+'.before-apm-'+token)
 os.link(path,backup,follow_symlinks=False)
 fd,tmp=tempfile.mkstemp(prefix='.e850-wlan-boot-',dir=path.parent)
 replaced=False
 try:
  with os.fdopen(fd,'wb') as f:
   os.fchmod(f.fileno(),0o644)
   f.write(candidate)
   f.flush()
   os.fsync(f.fileno())
  need(path.read_bytes()==backup.read_bytes()==old,'original worker changed')
  os.replace(tmp,path)
  replaced=True
  need(path.read_bytes()==candidate,'corrected worker readback differs')
  sync_directory(path.parent)
 except BaseException:
  if replaced:
   os.replace(backup,path)
   sync_directory(path.parent)
  raise
 finally:
  Path(tmp).unlink(missing_ok=True)

def apply():
 p=Path('/usr/local/libexec/e850-wlan-boot.py')
 source=Path(__file__).with_name('worker.py')
 token=sys.argv[1]
 need(re.fullmatch(r'[0-9a-f]{12}',token) is not None,'stage token')
 need(os.geteuid()==0 and digest(Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())==BOOT,'boot identity')
 need(out('findmnt','-rn','-o','SOURCE,FSTYPE','/')=='/dev/mmcblk0p24 ext4' and
      'rw' in out('findmnt','-rn','-o','OPTIONS','/').split(','),'root filesystem')
 need(out('systemctl','show','--value','-p','ActiveState','e850-wifi.service')=='failed','WLAN unit state')
 need(out('systemctl','is-enabled','e850-wifi.service')=='enabled','WLAN enable state')
 need(p.parent.resolve(strict=True)==p.parent and p.parent.stat().st_uid==0 and
      not p.parent.stat().st_mode&0o022,'worker directory')
 s=p.lstat()
 need(stat.S_ISREG(s.st_mode) and s.st_uid==0 and stat.S_IMODE(s.st_mode)==0o644,'original worker mode')
 old=p.read_bytes(); candidate=source.read_bytes()
 need(digest(old)==OLD and digest(candidate)==NEW,'worker hash differs')
 ns={'__name__':'wlan_repair_checks'}
 exec(compile(candidate,str(source),'exec'),ns)
 need(os.uname().release==ns['RELEASE'] and ns['read']('/sys/devices/system/cpu/online')=='0-7','native state')
 ns['temperature']()
 need(set(ns['MODULES']) <= ns['live_modules'](),'WLAN modules no longer all live')
 # An inert file update checks the continuous retained interval. The boot
 # service itself still requires its original initial-boot safety checks.
 m,begin=current_kernel(ns)
 print(f'WLAN_KMSG_AVAILABLE={begin}:{m.last}:{m.review_count}')
 m.close()
 iface=Path('/sys/class/net/wlan0')
 need(iface.is_dir(),'wlan0 absent')
 state='UP' if int(ns['read'](iface/'flags'),16)&1 else 'DOWN'
 link=out('/usr/sbin/iw','dev','wlan0','link')
 print('WLAN_LIVE='+state+':'+('UNASSOCIATED' if link=='Not connected.' else 'REVIEW'))
 replace_worker(p,old,candidate,token)
 print('WLAN_REPAIR=UPDATED')

if __name__=='__main__':
 try: apply()
 except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as e:
  reason=str(e) if type(e) is RuntimeError else type(e).__name__
  print('WLAN_REPAIR=HOLD '+reason)
  sys.exit(1)
'''
ASSOC_TARGET = '''import ipaddress,json,time

def associate():
 p=Path('/usr/local/libexec/e850-wlan-boot.py')
 need(os.geteuid()==0 and digest(Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())==BOOT,'boot identity')
 source=p.read_bytes()
 need(digest(source)==NEW,'installed worker differs')
 ns={'__name__':'wlan_live_checks'}
 exec(compile(source,str(p),'exec'),ns)
 need(os.uname().release==ns['RELEASE'] and ns['read']('/sys/devices/system/cpu/online')=='0-7','native state')
 need(set(ns['MODULES']) <= ns['live_modules']() and 'scsc_bt' not in ns['live_modules'](),'WLAN module state')
 need(int(ns['read']('/sys/class/net/wlan0/flags'),16)&1,'WLAN link no longer up')
 need(out('/usr/sbin/iw','dev','wlan0','link')=='Not connected.','WLAN already associated')
 need(out('systemctl','is-active','systemd-networkd.service')=='active','networkd state')
 unit='wpa_supplicant@wlan0.service'
 need(out('systemctl','show','--value','-p','ActiveState',unit)=='inactive','supplicant state')
 argv=out('systemctl','show','--value','-p','ExecStart',unit)
 need('wpa_supplicant-wlan0.conf' in argv and re.search(r'-i ?wlan0(?: |;)',argv),'supplicant template')
 profile=Path('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf')
 need(ns['file_mode'](profile,0o600) and 'domain_suffix_match="yonsei.ac.kr"' in ns['read'](profile),'saved profile')
 need(digest(Path('/etc/systemd/network/20-wlan0.network').read_bytes())==ns['DHCP_SHA'],'DHCP config')
 need('country 00: DFS-UNSET' in out('/usr/sbin/iw','reg','get'),'WLAN regulatory domain')
 phy=(Path('/sys/class/net/wlan0')/'phy80211').resolve(strict=True).name
 need(re.fullmatch(r'phy[0-9]+',phy) is not None,'WLAN PHY')
 enabled=[l.strip() for l in out('/usr/sbin/iw','phy',phy,'info').splitlines() if '2412 MHz' in l]
 need(enabled==['* 2412 MHz [1] (20.0 dBm)'],'authorized frequency unavailable')
 ns['temperature']()
 monitor,_=current_kernel(ns,2181)
 try:
  out('systemctl','--no-block','start',unit)
  print('WLAN_CURRENT=STARTED',flush=True)
  end=time.monotonic()+42
  while time.monotonic()<end:
   monitor.drain()
   ns['temperature']()
   status=subprocess.run(['/usr/sbin/wpa_cli','-p','/run/wpa_supplicant','-i','wlan0','status'],
                         capture_output=True,text=True,timeout=4)
   wpa=dict(l.split('=',1) for l in status.stdout.splitlines() if '=' in l)
   if status.returncode==0 and wpa.get('wpa_state')=='COMPLETED':
    need(wpa.get('key_mgmt') in ('WPA2/IEEE 802.1X/EAP','WPA2-EAP') and
         wpa.get('pairwise_cipher')=='CCMP' and wpa.get('freq')=='2412','WPA link security or frequency')
    info=json.loads(out('/usr/sbin/ip','-j','-4','addr','show','dev','wlan0'))
    addresses=[a for row in info if row.get('ifname')=='wlan0' for a in row.get('addr_info',[])
               if a.get('scope')=='global' and a.get('dynamic')]
    if addresses:
     need(len(addresses)==1,'ambiguous DHCP address')
     a=addresses[0]; ip=ipaddress.IPv4Interface(f"{a['local']}/{a['prefixlen']}")
     need(not (ip.ip.is_link_local or ip.ip.is_loopback or ip.ip.is_unspecified),'invalid DHCP address')
     monitor.drain()
     print('WLAN_CURRENT_IP='+str(ip))
     print('WLAN_CURRENT=EAP_DHCP_PASS')
     return
   time.sleep(1)
  raise RuntimeError('WLAN authentication or DHCP timeout')
 finally: monitor.close()

if __name__=='__main__':
 try: associate()
 except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as e:
  reason=str(e) if type(e) is RuntimeError else type(e).__name__
  print('WLAN_CURRENT=HOLD '+reason)
  sys.exit(1)
'''


def context():
    path = Path(__file__).resolve().with_name(HELPER)
    code = path.read_bytes()
    if hashlib.sha256(code).hexdigest() != HELPER_SHA:
        raise RuntimeError('Cold observation helper SHA-256 differs')
    cold = types.ModuleType(path.stem)
    cold.__file__ = str(path)
    exec(compile(code, str(path), 'exec'), cold.__dict__)
    helper, preflight, port = cold.load()
    evidence = port.PUBLIC / EVIDENCE
    if hashlib.sha256(evidence.read_bytes()).hexdigest() != EVIDENCE_SHA:
        raise RuntimeError('Actual WLAN stop evidence SHA-256 differs')
    with zipfile.ZipFile(evidence) as archive:
        if archive.testzip() is not None or archive.namelist() != ['summary.json']:
            raise RuntimeError('Actual WLAN stop archive differs')
        result = json.loads(archive.read('summary.json'))
    boot = result.get('boot_sha256', '')
    stops = [m[1] for row in result.get('observations', [])
             if (m := re.fullmatch(r'DRIVER_STOP=kernel fault at seq ([0-9]+)', row))]
    if result['status'] != 'WLAN_NOT_READY' or len(stops) != 1 or not re.fullmatch(r'[0-9a-f]{64}', boot):
        raise RuntimeError('Actual WLAN boot stop contract differs')
    return helper, preflight, port, boot, int(stops[0])


def plan(helper, port, boot, fault, token):
    queries = [
        f'''test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d' ' -f1)" = {boot} && '''
        f'test "$(uname -r)" = {port.RELEASE} && test "$(id -u)" = 0 && '
        'test "$(systemctl show -p ActiveState --value e850-wifi.service)" = failed',
        helper.wrap_python(TARGET) + ' ' + str(fault),
    ]
    marks = [f'WIFI_CHECK_{token}_{i}' for i in range(len(queries))]
    lines = [f"( {query} ); printf '\\n%s %s\\n' {mark} \"$?\"" for query, mark in zip(queries, marks, strict=True)]
    if max(len(line.encode('ascii')) for line in lines) > 1000 or any('\n' in line for line in lines):
        raise RuntimeError('WLAN fault canonical-line length guard')
    return lines, marks


def observe(helper, preflight, port, boot, fault, token):
    lines, marks = plan(helper, port, boot, fault, token)
    return invoke(helper, preflight, port, lines, marks, RECORD + '|' + MODULE, token)


def invoke(helper, preflight, port, lines, marks, fields_pattern, token, final_ms=12000):
    guard = "        if(!$rc.Success -or $rc.Groups[1].Value -ne '0'){throw [IO.InvalidDataException]::new()}"
    fields = ("        foreach($line in ($reply -split \"\x60n\")){\n"
              f"            if($line -cmatch '^(?:{fields_pattern})$'){{[Console]::WriteLine($line)}}\n"
              "        }\n")
    if preflight.QUERY.count(guard) != 1:
        raise RuntimeError('WLAN fault query boundary differs')
    preflight.QUERY = preflight.QUERY.replace(guard, fields + guard)
    if final_ms != 12000:
        deadline = r"        $reply=ReadUntil ('(?m)^'+$mark+' [0-9]+\n[\s\S]*'+$prompt) 12000"
        if preflight.QUERY.count(deadline) != 1:
            raise RuntimeError('WLAN association deadline boundary differs')
        preflight.QUERY = preflight.QUERY.replace(
            deadline, f'        $timeout=12000; if($i -eq $commands.Count-1){{$timeout={final_ms}}}\n'
                      + deadline.removesuffix('12000') + '$timeout')
    helper.commands = lambda *args: (lines, marks)
    return helper.invoke(preflight, port, token, post=True)


def corrected_worker():
    folder = Path(__file__).resolve().with_name('wlan-boot')
    source = folder / 'e850-wlan-boot.py'
    patch = folder / 'verified-wlbt-apm-progress.patch'
    if (hashlib.sha256(source.read_bytes()).hexdigest(), hashlib.sha256(patch.read_bytes()).hexdigest()) != (
            ORIGINAL_SHA, PATCH_SHA):
        raise RuntimeError('Worker or patch hash differs')
    with tempfile.TemporaryDirectory(prefix='e850-wlan-boot-') as scratch:
        result = Path(scratch) / 'worker.py'
        subprocess.run(['patch', '--batch', '--fuzz=0', '--silent', '-o', str(result), str(source), '-i', str(patch)],
                       check=True, capture_output=True, timeout=5)
        content = result.read_bytes()
    if hashlib.sha256(content).hexdigest() != CORRECTED_SHA:
        raise RuntimeError('Corrected worker SHA-256 differs')
    compile(content, 'corrected WLAN worker', 'exec')
    return content


def repair_plan(boot, token, content, retained=False):
    stage = '/run/e850-wlan-repair-' + ('d62b88cc7a5d' if retained else token)
    script_name = 'repair-' + token + '.py'
    identity = fr"""test "$(tr -d '\n' </proc/sys/kernel/random/boot_id | sha256sum | cut -d' ' -f1)" = {boot} && """
    expected_stage = (f'test "$(stat -c %f:%u:%a -- {stage})" = 41c0:0:700 && '
                      f'test "$(sha256sum {stage}/worker.py | cut -d\' \' -f1)" = {CORRECTED_SHA}'
                      if retained else f'mkdir -m 0700 {stage}')
    commands = [identity + f'test "$(findmnt -n -o FSTYPE /run)" = tmpfs && ' + expected_stage]
    script = (f'BOOT={boot!r}\nOLD={ORIGINAL_SHA!r}\nNEW={CORRECTED_SHA!r}\n' + REPAIR_TARGET).encode()
    compile(script, 'WLAN repair helper', 'exec')
    payloads = [(script_name, script)] if retained else [('worker.py', content), (script_name, script)]
    for file, raw in payloads:
        packed = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
        encoded = f'{stage}/{file}.b64'
        commands.extend(f"printf %s '{packed[i:i+700]}' >> {encoded}" for i in range(0, len(packed), 700))
        commands.append(f'base64 -d {encoded} | gzip -d > {stage}/{file}; '
                        f'test "$(sha256sum {stage}/{file} | cut -d\' \' -f1)" = {hashlib.sha256(raw).hexdigest()}')
    commands.append(f'python3 -I {stage}/{script_name} {token}')
    marks = [f'WIFI_CHECK_{token}_{i}' for i in range(len(commands))]
    lines = [f"( umask 077; {command} ); printf '\\n%s %s\\n' {mark} \"$?\""
             for command, mark in zip(commands, marks, strict=True)]
    if max(len(line.encode('ascii')) for line in lines) > 1000 or any('\n' in line for line in lines):
        raise RuntimeError('WLAN repair canonical-line length guard')
    return lines, marks


def repair(helper, preflight, port, boot, token):
    with zipfile.ZipFile(port.PUBLIC / FAULT_EVIDENCE) as archive:
        if (hashlib.sha256(Path(archive.filename).read_bytes()).hexdigest() != FAULT_SHA or
                archive.testzip() is not None or json.loads(archive.read('summary.json')).get('status') !=
                'FAULT_RECORD_COLLECTED'):
            raise RuntimeError('Actual WLAN fault evidence differs')
    prior = port.PUBLIC / REPAIR_STOP
    retained = prior.is_file()
    if retained:
        if hashlib.sha256(prior.read_bytes()).hexdigest() != REPAIR_STOP_SHA:
            raise RuntimeError('Previous WLAN repair result SHA-256 differs')
        with zipfile.ZipFile(prior) as archive:
            prior_result = json.loads(archive.read('summary.json'))
            if (archive.testzip() is not None or prior_result['steps'] != [[i, 0] for i in range(15)] + [[15, 1]] or
                    prior_result['repair'] != ['WLAN_REPAIR=HOLD kernel log sequence gap']):
                raise RuntimeError('Previous WLAN repair transfer boundary differs')
    lines, marks = repair_plan(boot, token, corrected_worker(), retained)
    rc, out, count = invoke(helper, preflight, port, lines, marks, REPAIR_FIELDS, token)
    result = preflight.parse(rc, out, count)
    rows = out.decode('ascii', errors='replace').splitlines()
    result['repair'] = [row for row in rows if re.fullmatch(REPAIR_FIELDS, row)]
    result['status'] = 'BOOT_WORKER_UPDATED' if (rc == 0 and rows.count('WLAN_REPAIR=UPDATED') == 1 and
                                                result['steps'] == [(i, 0) for i in range(count)]) else 'REPAIR_HOLD'
    result['restart'] = 'NOT_RUN'
    return result, []


def associate(helper, preflight, port, boot, token):
    prior = port.PUBLIC / LIVE_READY
    if hashlib.sha256(prior.read_bytes()).hexdigest() != LIVE_READY_SHA:
        raise RuntimeError('Current live WLAN evidence SHA-256 differs')
    with zipfile.ZipFile(prior) as archive:
        observed = json.loads(archive.read('summary.json'))
        if archive.testzip() is not None or observed['steps'] != [[i, 0] for i in range(7)] or observed['repair'] != [
                'WLAN_KMSG_AVAILABLE=103:2181:75', 'WLAN_LIVE=UP:UNASSOCIATED', 'WLAN_REPAIR=UPDATED']:
            raise RuntimeError('Current WLAN software and device evidence differs')
    stage = '/run/e850-wlan-repair-d62b88cc7a5d'
    src = stage + '/associate-' + token + '.py'
    original_entrypoint = "\nif __name__=='__main__':"
    if REPAIR_TARGET.count(original_entrypoint) != 1:
        raise RuntimeError('WLAN repair target entrypoint boundary differs')
    code = f'BOOT={boot!r}\nNEW={CORRECTED_SHA!r}\n' + REPAIR_TARGET.split(original_entrypoint, 1)[0] + '\n' + ASSOC_TARGET
    raw = code.encode()
    compile(raw, 'current WLAN association', 'exec')
    packed = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
    commands = [fr"""test "$(tr -d '\n' </proc/sys/kernel/random/boot_id | sha256sum | cut -d' ' -f1)" = {boot} && """
                f'test "$(stat -c %f:%u:%a -- {stage})" = 41c0:0:700 && test ! -e {src}.b64 && test ! -L {src}.b64']
    commands.extend(f"printf %s '{packed[i:i+650]}' >> {src}.b64" for i in range(0, len(packed), 650))
    commands.extend((f'base64 -d {src}.b64 | gzip -d > {src}; '
                     f'test "$(sha256sum {src} | cut -d\' \' -f1)" = {hashlib.sha256(raw).hexdigest()}',
                     f'python3 -I {src}'))
    marks = [f'WIFI_CHECK_{token}_{i}' for i in range(len(commands))]
    lines = [f"( umask 077; {cmd} ); printf '\\n%s %s\\n' {mark} \"$?\""
             for cmd, mark in zip(commands, marks, strict=True)]
    if max(len(line.encode('ascii')) for line in lines) > 1000 or any('\n' in line for line in lines):
        raise RuntimeError('Current WLAN canonical-line length guard')
    rc, out, count = invoke(helper, preflight, port, lines, marks, ASSOC_FIELDS, token, final_ms=55000)
    result = preflight.parse(rc, out, count)
    rows = [row for row in out.decode('ascii', errors='replace').splitlines() if re.fullmatch(ASSOC_FIELDS, row)]
    ips = [row.split('=', 1)[1] for row in rows if row.startswith('WLAN_CURRENT_IP=')]
    result['current'] = [row for row in rows if not row.startswith('WLAN_CURRENT_IP=')]
    if (rc == 0 and result['steps'] == [(i, 0) for i in range(count)] and len(ips) == 1 and
            result['current'] == ['WLAN_CURRENT=STARTED', 'WLAN_CURRENT=EAP_DHCP_PASS']):
        result.update(status='CURRENT_WLAN_EAP_DHCP_PASS', ipv4=ips[0])
    else:
        result['status'] = 'CURRENT_WLAN_HOLD'
    return result, []


def parse(preflight, rc, out, count, fault):
    result = preflight.parse(rc, out, count)
    rows = out.decode('ascii', errors='replace').splitlines()
    records = []
    for row in rows:
        if m := re.fullmatch(RECORD, row):
            records.append({'seq': int(m[1]), 'priority': int(m[2]), 'mono_us': int(m[3]),
                            'text': base64.b64decode(m[4], validate=True).decode('utf-8', errors='replace')})
    seen = [entry['seq'] for entry in records]
    result['status'] = 'FAULT_RECORD_STOP'
    if (rc == 0 and result['steps'] == [(i, 0) for i in range(count)] and rows.count('PHASE=COMPLETE') == 1
            and seen == list(range(fault - 4, fault + 5))):
        result['status'] = 'FAULT_RECORD_COLLECTED'
    result['fault_seq'] = fault
    result['modules'] = [row.removeprefix('KMODULE=') for row in rows if re.fullmatch(MODULE, row)]
    return result, records


def main():
    if sys.argv[1:] not in (['--run'], ['--repair-boot'], ['--associate-existing']):
        raise SystemExit('Usage: e850-wifi-boot-fault.py --run | --repair-boot | --associate-existing')
    helper, preflight, port, boot, fault = context()
    token = secrets.token_hex(6)
    try:
        if sys.argv[1] == '--repair-boot':
            result, records = repair(helper, preflight, port, boot, token)
        elif sys.argv[1] == '--associate-existing':
            result, records = associate(helper, preflight, port, boot, token)
        else:
            rc, out, count = observe(helper, preflight, port, boot, fault, token)
            result, records = parse(preflight, rc, out, count, fault)
    except (ValueError, OSError, subprocess.SubprocessError, RuntimeError) as exc:
        result, records = {'status': 'FAULT_RECORD_STOP', 'failure': type(exc).__name__}, []
    name = 'e850-wifi-boot-fault-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + token + '.zip'
    with zipfile.ZipFile(port.PUBLIC / name, 'x', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('summary.json', json.dumps(result, indent=2) + '\n')
        archive.writestr('private-kmsg.json', json.dumps(records, indent=2) + '\n')
    print(json.dumps({key: value for key, value in result.items() if key != 'ipv4'}, indent=2), flush=True)
    print('RESULT', port.PUBLIC / name)
    return 0 if result['status'] in ('FAULT_RECORD_COLLECTED', 'BOOT_WORKER_UPDATED', 'CURRENT_WLAN_EAP_DHCP_PASS') else 1


if __name__ == '__main__':
    raise SystemExit(main())

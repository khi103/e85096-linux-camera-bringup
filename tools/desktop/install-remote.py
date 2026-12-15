#!/usr/bin/env python3
"""Install the release-pinned E850 VPN service through the working ACM link."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import runpy
import secrets
import subprocess
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
DEBS = {
    'iptables': '5cb1974950a07f89c2d61a20e62d2dbcd882acb6d522d36ad3c690f6f5d3c643',
    'libip4tc2': 'fc5b488a30f697d13c8547ca32cebf53880141af77ec36c58b04f899b5708208',
    'libip6tc2': 'f921206811bbda3dfa03995142ee704fd13f2bb07291ed418bd41fbea3a1d8cc',
    'libxtables12': '8884a42f98b989e5ba2e91d931b5c6e9eb72568e5d3001d97d73d7913890a7b3',
}
TGZ = '76acc25127c51ea02241030e996e986144d8b9e1097140bba84bd37853ed0c28'
BIN = {'tailscaled':'f0e9465e0ecf2fdc7a2761de795f2038f71c713042f070fc2051dde86f562174',
       'tailscale':'d260234fea46a964294aa893207d5b1ad8c38e04f5a025a70487ffc3ad53967b'}
TARGET = r'''
import ipaddress, json, shutil, socket, tarfile, time, urllib.request
base = Path(__file__).parent
root = Path('/opt/e850-remote')
unit = Path('/etc/systemd/system/e850-tailscaled.service')
dnsunit = unit.with_name('e850-remote-dns.service')
drop = Path('/etc/systemd/network/20-wlan0.network.d')
conf = drop/'40-remote-gateway.conf'
log = base/'progress'
def record(text):
    with log.open('a') as f: print('REMOTE='+text, file=f)

def gw():
    idx = int(Path('/sys/class/net/wlan0/ifindex').read_text())
    lease = Path('/run/systemd/netif/leases',str(idx)).read_text()
    router = re.findall(r'(?m)^ROUTER="?([0-9.]+)"?$',lease)
    need(len(router)==1,'DHCP router')
    a = json.loads(out('ip','-j','-4','addr','show','dev','wlan0','scope','global','dynamic'))[0]['addr_info']
    need(len(a)==1, 'WLAN address')
    ip = ipaddress.IPv4Interface(a[0]['local']+'/'+str(a[0]['prefixlen']))
    gateway = ipaddress.IPv4Address(router[0])
    need(gateway in ip.network and gateway not in (ip.ip,ip.network.network_address,
         ip.network.broadcast_address) and not gateway.is_multicast,'off link')
    return str(gateway)

def check():
    mon.drain()
    ns['temperature']()

def fetch(url,path,sha,limit):
    if not path.exists():
        request = urllib.request.Request(url,headers={'User-Agent':'E850-install/1'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request,timeout=12) as src:
            need(src.url == url and src.status == 200,'download origin')
            with path.open('xb') as dst:
                while block := src.read(262144):
                    check()
                    need(dst.tell()+len(block)<=limit,'download size')
                    dst.write(block)
    need(digest(path.read_bytes()) == sha,'artifact hash')
    check()

def newfile(p,data,mode=0o644):
    with p.open('xb') as f:
        f.write(data)
        os.fchmod(f.fileno(),mode)
        f.flush()
        os.fsync(f.fileno())
    need(p.read_bytes()==data and ns['file_mode'](p,mode),'readback')
    sync_directory(p.parent)

def install():
    need(os.geteuid()==0 and digest(Path('/proc/sys/kernel/random/boot_id').read_bytes().strip())==BOOT,'boot')
    need(os.uname().release==ns['RELEASE'] and ns['read']('/sys/devices/system/cpu/online')=='0-7','native')
    need(out('findmnt','-rn','-o','SOURCE,FSTYPE','/')=='/dev/mmcblk0p24 ext4'
         and 'rw' in out('findmnt','-rn','-o','OPTIONS','/').split(',') and
         out('findmnt','-rn','-o','FSTYPE','/run')=='tmpfs','storage')
    need(shutil.disk_usage('/').free>400*1024**2 and shutil.disk_usage('/run').free>100*1024**2,'capacity')
    need(out('systemctl','is-active','e850-platform')=='active' and
         out('systemctl','is-active','systemd-networkd')=='active' and
         'wpa_state=COMPLETED' in out('wpa_cli','-i','wlan0','status').splitlines(),'platform or WLAN')
    need(ns['digest'](Path('/etc/systemd/network/20-wlan0.network'))==ns['DHCP_SHA'],'network profile')
    need(not out('ip','-4','route','show','default') and Path('/dev/net/tun').is_char_device(),'default or tun')
    for item in (root,unit,dnsunit,drop,Path('/var/lib/tailscale'),Path('/run/tailscale'),
                 Path('/run/e850-remote-dns'),
                 Path('/sys/class/net/tailscale0'),unit.parent/'multi-user.target.wants'/unit.name):
        need(not os.path.lexists(item),'existing install')
    for d in (root.parent,unit.parent,drop.parent):
        need(d.resolve()==d and d.stat().st_uid==0 and not d.stat().st_mode & 0o022,'unsafe directory')
    idle(mon,ns['temperature'])
    route=['default','via',gw(),'dev','wlan0','metric','1024','proto','static']
    check()
    record('GATEWAY_CHECKED')
    out('ip','-4','route','add',*route)
    keep=False
    try:
        need(len(out('ip','-4','route','show','default').splitlines())==1,'route')
        record('DNS')
        need(Path('/etc/resolv.conf').read_bytes()==(base/'resolv.conf').read_bytes(),'resolver binding')
        ips=socket.getaddrinfo('pkgs.tailscale.com',443,socket.AF_INET,socket.SOCK_STREAM)
        need(ips and all(ipaddress.ip_address(i[4][0]).is_global for i in ips),'DNS result')
        record('DOWNLOAD')
        tgz=base/'tailscale.tgz'
        fetch('https://pkgs.tailscale.com/stable/tailscale_1.106.6_arm64.tgz',tgz,TGZ,38461748)
        record('TGZ_OK')
        for name,sha in DEBS.items():
            fetch('https://deb.debian.org/debian/pool/main/i/iptables/'+name+'_1.8.9-2_arm64.deb',
                  base/(name+'.deb'),sha,400000)
        record('DEBS_OK')
        idle(mon,ns['temperature'])
        root.mkdir(mode=0o700)
        try:
            with tarfile.open(tgz) as tar:
                for name,sha in BIN.items():
                    check()
                    raw=tar.extractfile('tailscale_1.106.6_arm64/'+name).read()
                    need(digest(raw)==sha,'binary hash')
                    newfile(root/name,raw,0o755)
                    del raw
            for name in DEBS:
                ns['command'](['dpkg-deb','-x',str(base/(name+'.deb')),str(root)],mon)
                check()
            sbin=root/'usr/sbin'
            lib=root/'usr/lib/aarch64-linux-gnu'
            env=dict(os.environ,LD_LIBRARY_PATH=str(lib),XTABLES_LIBDIR=str(lib/'xtables'))
            for tool in ('iptables','ip6tables'):
                for suffix in ('','-save','-restore'):
                    (sbin/(tool+suffix)).symlink_to(tool+'-legacy'+suffix)
                v=subprocess.check_output([sbin/tool,'--version'],env=env,timeout=4)
                need(b'1.8.9 (legacy)' in v,'xtables')
            need(out(str(root/'tailscale'),'version').splitlines()[0]=='1.106.6','version')
            record('BINARIES_OK')
            check()
            drop.mkdir(mode=0o755)
            drop.chmod(0o755)
            newfile(conf,GATEWAY)
            newfile(root/'e850-dhcp-dns.py',DNS)
            newfile(dnsunit,DNSUNIT)
            newfile(unit,UNIT)
            ns['command'](['systemctl','daemon-reload'],mon)
            need(out('systemctl','show','--value','-p','FragmentPath',unit.name)==str(unit)
                 and not out('systemctl','show','--value','-p','DropInPaths',unit.name),'unit mismatch')
            record('STARTING')
            check()
            ns['command'](['systemctl','start',unit.name],mon,timeout=35)
            check()
            need(out('systemctl','is-active',unit.name)=='active','daemon')
            state=json.loads(out(str(root/'tailscale'),'status','--json'))['BackendState']
            need(state in ('NeedsLogin','NoState','Stopped'),'unexpected identity')
            ns['command'](['systemctl','enable',unit.name],mon)
            need(out('systemctl','is-enabled',unit.name)=='enabled','enable')
            check()
            keep=True
            record('ACTIVE '+state+' '+str(mon.last))
        except BaseException:
            record('CHECK_INSTALL')
            raise
    finally:
        if not keep:
            out('ip','-4','route','del',*route)
            need(not out('ip','-4','route','show','default'),'route restore')
            record('RESTORED')

def worker():
    global mon,ns
    raw=Path('/usr/local/libexec/e850-wlan-boot.py').read_bytes()
    need(digest(raw)==WORKER,'worker identity')
    ns={'__name__':'guards'}
    exec(compile(raw,'guards','exec'),ns)
    mon,start=current_kernel(ns,2181)
    record('KMSG '+str(start)+' '+str(mon.last))
    try: install()
    finally: mon.close()

if __name__=='__main__':
    if len(sys.argv)==1:
        resolver={'__name__':'dhcp'}
        exec(compile(DNS,'dns','exec'),resolver)
        resolver['prepare'](base,1)
        out('systemd-run','--unit='+base.name,'--no-block','--property=RuntimeMaxSec=210',
            '--property=BindReadOnlyPaths='+str(base/'resolv.conf')+':/etc/resolv.conf',
            '--property=UMask=0077','/usr/bin/python3','-I',__file__,'worker')
        print('REMOTE=LAUNCHED')
    else:
        try: worker()
        except Exception as e:
            reason=str(e) if type(e)==RuntimeError else type(e).__name__
            if isinstance(e,urllib.error.URLError): reason+=' '+type(e.reason).__name__
            record('HOLD '+re.sub(r'[^A-Za-z0-9_. -]','_',reason)[:90])
            sys.exit(1)
        record('DONE')
'''

def checked(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise RuntimeError('Changed input '+path.name)
    return raw

def plan():
    desktop=HERE/'install-desktop.py'
    checked(desktop,'4048210aaf7eb45522ae15b9f6bea0abe2b2ecf7d889522807665617c11021af')
    d=runpy.run_path(str(desktop))
    wlan=d['prior']('wifi-boot-fault','35354fc4c16e8b9574ea31db74a94cd0e38110350cc43d2930935a5b86d5de29')
    idle=d['prior']('wifi-boot-apply-resume','65afd081073e45e95f6a77230574459312d2f2cee81ebebd5267023fc5c2f738')
    helper,pre,port,boot,_=wlan['context']()
    token=secrets.token_hex(6)
    stage='/run/e850-remote-stage-'+token
    common=wlan['REPAIR_TARGET'].split('def replace_worker(')[0]
    inputs=dict(BOOT=boot,WORKER=wlan['CORRECTED_SHA'],DEBS=DEBS,TGZ=TGZ,BIN=BIN,
        UNIT=checked(HERE/'e850-tailscaled.service','2b215d6b83fb6a9d7ed24c4142a24666643f8ab99940ecc4774d611fd489b6da'),
        DNS=checked(HERE/'e850-dhcp-dns.py','60cebf0efdfb0e3e6f2abd069a5737b27bf83473982e1221f9f1440e08b687be'),
        DNSUNIT=checked(HERE/'e850-remote-dns.service','a177f9ec242660979e2d9b467f51264bb2fc7e041a7b975541109006b49fc506'),
        GATEWAY=checked(HERE/'40-remote-gateway.conf','189a341575428d22d25b500c93edb9ee6a6fe0888da950536ae0e6ba1cf87990'))
    body=(''.join(k+'='+repr(v)+'\n' for k,v in inputs.items())+common+idle['IDLE']+'\n'+TARGET).encode()
    lines,marks,sha=d['transfer'](pre,port,boot,token,stage,body)
    return wlan,helper,pre,port,boot,token,stage,lines,marks,sha

def main():
    if sys.argv[1:]!=['--install']: raise SystemExit('Use --install')
    wlan,h,p,port,boot,t,stage,lines,marks,sha=plan()
    result=dict(status='HOLD',payload_sha256=sha)
    pattern=r'REMOTE=[A-Za-z0-9_. -]{1,110}|WLAN_IDLE_[A-Za-z0-9 _-]{1,110}'
    def run(commands,keys):
        rc,raw,n=wlan['invoke'](h,p,port,commands,keys,pattern,t,25000)
        parsed=p.parse(rc,raw,n)
        rows=raw.decode('ascii',errors='replace').splitlines()
        result['steps']=parsed['steps']
        result['events']=[s for s in rows if re.fullmatch(pattern,s)]
        if rc or parsed['steps']!=[(i,0) for i in range(n)] or rows.count('PHASE=COMPLETE')!=1:
            raise RuntimeError('ACM')
    try:
        orig=p.QUERY
        try: run(lines,marks)
        finally: p.QUERY=orig
        if 'REMOTE=LAUNCHED' not in result['events']: raise RuntimeError('launch')
        result['transfer']=result['steps']
        mark='WIFI_CHECK_'+t+'_0'
        poll=(f'test "$(sha256sum {stage}/provision.py | cut -c1-64)" = {sha} || exit 2; '
              f'f={stage}/progress; for i in $(seq 1 16); do grep -qE "^REMOTE=(DONE|HOLD)" "$f" 2>/dev/null && break; sleep 1; done; cat "$f"')
        wire=f"""( {poll} ); printf '\\n%s %s\\n' {mark} "$?" """
        until=time.monotonic()+220
        while time.monotonic()<until:
            try: run([wire],[mark])
            finally: p.QUERY=orig
            events=result['events']
            print(events,flush=True)
            if any(e.startswith('REMOTE=HOLD') for e in events): break
            if events and events[-1]=='REMOTE=DONE':
                if any(e.startswith('REMOTE=ACTIVE ') for e in events): result['status']='VPN_INSTALLED'
                break
    except (RuntimeError,subprocess.SubprocessError,OSError) as e:
        result['error']=type(e).__name__
    path=port.PUBLIC/('e850-remote-'+datetime.now().strftime('%Y%m%d-%H%M%S-')+t+'.zip')
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z: z.writestr('summary.json',json.dumps(result))
    with zipfile.ZipFile(path) as z:
        if z.testzip(): raise RuntimeError('CRC')
    print(result['status'],path.name,path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest(),result)
    return int(result['status']!='VPN_INSTALLED')

if __name__=='__main__':
    sys.exit(main())

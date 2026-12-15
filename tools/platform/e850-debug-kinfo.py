"""Bind the existing Samsung debug-kinfo provider once per approved profile boot."""
import hashlib, io, os, re, runpy, subprocess, time
from pathlib import Path as P

KINFO_ID=[265152,'fab917c3a6e9e29d9721b006ecf5f774cdb87c4bb1283c6a594eeeaa1ac7e81a']
ROOT=P('/opt/e850-platform')
def need(value,reason):
    if not value:raise RuntimeError(reason)

def ident(path):
    return [path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest()]

for file,digest in [('startup.py','f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee'),
                    ('startup-plan.json','422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16')]:
    p=ROOT/file
    need(p.resolve(strict=True)==p and p.stat().st_uid==0 and not p.stat().st_mode&0o022
         and ident(p)[1]==digest,'unexpected platform runtime')
platform=runpy.run_path(str(ROOT/'startup.py'))
REL,read,temps,Monitor=(platform[k] for k in ('REL','read','temps','Monitor'))

def health():
    platform['state'](False)
    need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and
         read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')

def monitor():
    # The platform service has already validated the prefix. Require byte overlap
    # before continuing from the oldest record still in the live ring.
    mon=Monitor.__new__(Monitor)
    mon.raw=io.BytesIO()
    mon.text=[]
    mon.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
    try:
        os.lseek(mon.fd,0,0)
        first=os.read(mon.fd,65536)
        n=int(first.split(b',',2)[1])
        prefix=P('/run/e850-platform-startup.kmsg').read_bytes()
        need(b'\n'+first in b'\n'+prefix,'uncovered kernel log gap')
        mon.last=n-1
        os.lseek(mon.fd,0,0)
        mon.drain()
        need(mon.raw.getvalue().startswith(first),'log changed')
        return mon
    except BaseException:
        mon.close()
        raise

def modules():
    return {v[0]:v[4] for v in map(str.split,read('/proc/modules').splitlines())}

def deferred():
    return [l.split()[0] for l in read('/sys/kernel/debug/devices_deferred').splitlines() if l.strip()]

def preflight():
    health()
    name='debug_snapshot_debug_kinfo'
    nodes=('dss-debug-kinfo','debug-kinfo')
    dt=P('/proc/device-tree')
    area,=(dt/'reserved-memory').glob('debug_kinfo_reserved@*')
    ph=area.joinpath('phandle').read_bytes()
    need(ph==bytes.fromhex('00000026') and (area/'reg').read_bytes()==bytes.fromhex('00000000fcfff00000001000')
         and (area/'no-map').read_bytes()==b'' and os.sysconf('SC_PAGE_SIZE')==4096,'reservation')
    need(len(re.findall(r'(?mi)^\s*fcfff000-fcffffff : reserved\s*$',read('/proc/iomem')))==1,'iomem reservation')
    devices=P('/sys/bus/platform/devices')
    for n,c in zip(nodes,(b'samsung,debug-snapshot-debug-kinfo',b'google,debug-kinfo')):
        need((dt/n/'memory-region').read_bytes()==ph and (dt/n/'compatible').read_bytes()==c+b'\0','DT consumer')
        dev=devices/n
        need((dev/'of_node').resolve(strict=True)==(dt/n).resolve(strict=True)
             and not os.path.lexists(dev/'driver'),'device changed')
    path=P(subprocess.check_output(['modinfo','-n',name],timeout=5,text=True).strip())
    expected=P('/lib/modules')/REL/'kernel/drivers/soc/samsung/debug/debug-snapshot-debug-kinfo.ko'
    need(path.resolve(strict=True)==expected.resolve(strict=True) and ident(path)==KINFO_ID
         and path.stat().st_uid==0 and not path.stat().st_mode&0o022,'unexpected provider')
    need(read('/proc/sys/kernel/modules_disabled')=='0' and not (P('/sys/module')/name).exists(),'module state')
    need('debug-kinfo' in deferred() and not os.path.lexists('/run/e850-kinfo-attempted'),'not pending or already attempted')
    need(int(re.search(r'(?m)^MemAvailable:\s+(\d+) kB$',read('/proc/meminfo'))[1])>65536,'low free memory')
    return name,nodes,devices,path

def main():
    mon=monitor()
    try:
        deadline=time.monotonic()+30
        while True:
            health()
            mon.drain()
            if max(temps().values())<=44000:break
            need(time.monotonic()<deadline,'thermal headroom')
            time.sleep(.5)
        name,nodes,devices,path=preflight()
        mon.drain()
        need(max(temps().values())<=44000 and ident(path)==KINFO_ID,'provider or temperature changed')
        P('/run/e850-kinfo-attempted').mkdir(mode=0o700)
        print('KINFO_REQUEST_ONCE',flush=True)
        subprocess.run(['insmod',str(path)],check=True,timeout=10)
        end=time.monotonic()+8
        while True:
            mon.drain()
            drivers=[(devices/n/'driver').resolve(strict=True).name if (devices/n/'driver').is_symlink() else '-' for n in nodes]
            if (modules().get(name)=='Live' and drivers==['debug-snapshot-debug-kinfo','debug-kinfo']
                and 'debug-kinfo' not in deferred()):break
            need(time.monotonic()<end,'binding incomplete')
            time.sleep(.25)
        need((devices/nodes[0]/'driver/module').resolve(strict=True)==P('/sys/module')/name,'provider binding')
        health()
        mon.drain()
        print('KINFO_BOUND_PASS',*drivers,flush=True)
    finally:
        mon.close()

if __name__=='__main__':
    main()

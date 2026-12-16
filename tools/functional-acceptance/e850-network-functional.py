#!/usr/bin/env python3
"""Consolidated USB host / Ethernet / NPU enumeration, then approved WLAN scan.
Retains the saved CPU8/OV/HDMI profile. No boot/env change, flash, BT activation,
DVS swap, or blind retry. Physical ACM disconnect and explicit restore cue.
"""
import hashlib, io, json, os, re, sys, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BOOT='fbfe06e8-c234-43cc-a10b-9bd4b3795326'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
READYZIP='e850-usb-host-ready-20261214-132516-ab2216.zip'; READY_SHA='e7f4066e087e25923c39f073e59cd758cb61417cec25da3cce029eda9a689281'
READY_HELPER='e850-usb-host-ready.py'; READY_HELPER_SHA='5dc38915be7d5fcdff44998147d78a578d2a8781a91b4511a367aa7f8c975e27'
POWER='e850-autonomous-hdmi-power-20261214-125343-ffe3c2.zip'; POWER_SHA='5da2cc1cb3be30bf05478a8e6e0b28a146fd4b88ff4e4553497a24acb4eaa74d'
POWER_HELPER='e850-autonomous-hdmi-power.py'; POWER_HELPER_SHA='ff3341a092cad4948f75f27578f2c7e51be16a4c67fb3ae3557c4a97df531d70'
SOURCE='e850-remaining-runtime-inputs-1tdrdnnz.zip'; SOURCE_SHA='c1a2f94e99372cc79e5e3671efa383db76f39b7dbb1f9320ada9c9ff64f35228'
GRAPH='e850-r3-integration-20261209-134150-bf2663.zip'; GRAPH_SHA='104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9'
CAND='/opt/e850-residual-trial/peripheral-candidates/'
ETH={CAND+'smsc.ko':[435128,'f7ad43d95a7aaaeb322b0d674facd94b3372beadf6f687046a9849a5d321ac06'],CAND+'smsc95xx.ko':[749160,'724cab4730f43c6de02e9b1b1dcec9d06bd3b32b477575e3c078a02a320909d2']}
FW=CAND+'wlbt-firmware-host-only.tar.gz'; FW_ID=[1478281,'775450bb074237ac2577fee11a8a8143258d465a0b5ca5617e79ba273df56c7c']
WAIT=45; PORT_WINDOW=25

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(b):return [len(b),sha(b)]
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+p.name);return b
def load(name,h):
    p=P/name;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h,65536),str(p),'exec'),m.__dict__);return m
def note(s):print(s,flush=True)
def jwrite(p,v):
    with p.open('x') as f:json.dump(v,f,indent=2,sort_keys=True);f.write('\n')
def inputs(ready,power,graph):
    need(ident(ready)==[3775,READY_SHA] and sha(power)==POWER_SHA and sha(graph)==GRAPH_SHA,'Archived input changed')
    with zipfile.ZipFile(io.BytesIO(ready)) as z:
        need(z.testzip() is None and len(z.namelist())==2 and set(z.namelist())=={'session.log','usb-host-ready.json'},'Ready ZIP inventory/CRC')
        r=json.loads(z.read('usb-host-ready.json'));s=z.read('session.log').decode();need('STOP:' not in s and r['scope']=='READ_ONLY_PREREQUISITES_NOT_HOST_FUNCTIONAL_TEST','Prior query incomplete')
        need(r['role']=={'b_sess':'1','boot':BOOT,'driver':'/sys/bus/platform/drivers/exynos-dwc3','dt_dr_mode':'peripheral\0','id':'1','retry_disable':'0','state':'b_peripheral','udc':[{'name':'13600000.dwc3','state':'configured'}],'xhci_bound':[],'xhci_module_loaded':False},'Prior role differs')
        for n in ('xhci_exynos','scsc_mx','scsc_wlan','scsc_bt'):
            d=r['tools']['modules'][n];need(d['filename']['rc']==d['vermagic']['rc']==0 and d['vermagic']['value'].split()[0]==REL,'Prior module ABI differs '+n)
    with zipfile.ZipFile(io.BytesIO(power)) as z:
        need(z.testzip() is None,'POWER CRC');a=json.loads(z.read('acceptance.json'));need(a['boot']==BOOT and a['saved_profile_boot']==a['physical_hdmi']==a['autonomous_core_and_bridge']=='PASS','POWER evidence differs')
        with zipfile.ZipFile(io.BytesIO(z.read('target-result.zip'))) as t:
            need(t.testzip() is None,'POWER inner CRC');k=t.read('kernel.kmsg');rj=json.loads(t.read('result.json'));core=rj['core_prefix'];need(ident(k)==[157231,'60f593a8b9e1edf751c61227c8304adbfae1d69b4eba1be7f1c52b88e1a2e7c6'] and ident(k[:core[0]])==core and rj['boot']==BOOT,'POWER log prefix changed')
    with zipfile.ZipFile(io.BytesIO(graph)) as z:
        need(z.testzip() is None,'Graph CRC');g=json.loads(z.read('module-graph.json'))['modules'];cfg=z.read('build/config.txt').decode().splitlines();need(all(n in cfg for n in ('CONFIG_USB_XHCI_EXYNOS=m','CONFIG_USB_USBNET=y','CONFIG_PHYLIB=y','CONFIG_SCSC_CORE=m','CONFIG_SCSC_WLAN=m','# CONFIG_SCSC_BT_BLUEZ is not set')),'Config differs')
    # Only the new, reviewed wireless dependencies may be loaded. Non-WLBT
    # dependencies must already be live. Avoid modprobe side-effect install rules.
    order=[];seen=set();visiting=set()
    def visit(n):
        need(n not in visiting and n in g,'Dependency cycle/missing '+n)
        if n in seen:return
        visiting.add(n)
        for d in g[n]['depends']:visit(d)
        visiting.remove(n);seen.add(n);order.append(n)
    visit('scsc_mx');visit('scsc_wlan');wlan=[n for n in order if n.startswith('scsc_')];need(wlan==['scsc_log_collection','scsc_logring','scsc_platform_mif','scsc_mx','scsc_wifilogger','scsc_wlan'],'Wireless order differs')
    visit('xhci_exynos');mods={n:g[n] for n in order}
    for n in wlan+['xhci_exynos']:
        need(g[n]['vermagic'].split()[0]==REL and not g[n]['softdep'] and re.fullmatch(r'kernel/[A-Za-z0-9_.+/-]+\.ko',g[n]['path']) is not None and '..' not in Path(g[n]['path']).parts,'Module contract differs '+n)
    return k,core,mods,wlan

COMMON=r'''
import socket,struct,stat,tarfile,io,ipaddress
ROLE=P('/sys/bus/platform/devices/13600000.usb');UDC=P('/sys/class/udc/13600000.dwc3/state');XDR=P('/sys/bus/platform/drivers/xhci-hcd-exynos')
class Halt(RuntimeError):pass
def guard(mon):mon.drain();temps()
def pause(mon,seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:guard(mon);time.sleep(min(.25,max(0,end-time.monotonic())))
def tty(msg):
    need(P('/dev/tty1').is_char_device(),'TTY1 absent; no detached trial')
    fd=os.open('/dev/tty1',os.O_WRONLY|os.O_NOCTTY|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        b=('\nE850 NETWORK: '+msg+'\n').encode('ascii');need(os.write(fd,b)==len(b),'Short tty1 status write')
    finally:os.close(fd)
    print('OPERATOR_CUE '+msg,flush=True)
def check_services():
    for name in ('e850-platform.service','e850-hdmi-init.service'):
        r=subprocess.run(['systemctl','show',name,'-p','ActiveState','-p','SubState','-p','Result','-p','ExecMainStatus'],capture_output=True,text=True,timeout=8)
        need(r.returncode==0 and dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainStatus':'0'},'Saved startup differs '+name)
def roles():
    need(ROLE.is_dir() and (ROLE/'driver').resolve(strict=True).name=='exynos-dwc3','Wrong USB controller')
    return {n:read(ROLE/n) for n in ('state','id','b_sess','retry_disable')}
def bound():return sorted(x.name for x in XDR.glob('*') if x.is_symlink() and x.name!='module')
def live(n):
    return any(l.split()[0]==n and l.split()[4]=='Live' for l in read('/proc/modules').splitlines())
def builtin(n):
    p=P('/lib/modules')/REL/'modules.builtin'
    return p.is_file() and any(P(l).stem.replace('-','_')==n for l in read(p).splitlines())
def available(n):return live(n) or builtin(n)
def mi(path,field):
    r=subprocess.run(['modinfo','-F',field,str(path)],capture_output=True,text=True,timeout=5);need(r.returncode==0,'modinfo '+str(path)+' '+field);return r.stdout.strip()
def module_file(n):
    v=MODS[n];p=P('/lib/modules')/REL/v['path'];need(ident(p)==[v['bytes'],v['sha256']] and mi(p,'name').replace('-','_')==n and mi(p,'vermagic')==v['vermagic'] and sorted(x.replace('-','_') for x in mi(p,'depends').split(',') if x)==sorted(v['depends']),'Installed module identity differs '+n);return p
def cmd(mon,args,seconds,allow_failure=False,report=True):
    guard(mon);print('EXEC '+json.dumps([str(x) for x in args]),flush=True)
    # Do not use timeout(1)/SIGKILL against an in-progress driver probe.
    # If hung or faulted, the worker remains in a no-further-action hold until
    # the child exits. Host must not attempt another role/firmware operation.
    import tempfile
    with tempfile.TemporaryFile(dir=STAGE) as out:
        p=subprocess.Popen([str(x) for x in args],stdout=out,stderr=subprocess.STDOUT);end=time.monotonic()+seconds;err=None
        while p.poll() is None:
            try:guard(mon)
            except Exception as ex:
                if err is None:err=str(ex);print('HOLD: '+err+'; awaiting child exit, no signal sent',flush=True)
            if time.monotonic()>end and err is None:err='command deadline exceeded';print('HOLD: '+err+'; no signal sent',flush=True)
            time.sleep(.25)
        out.seek(0);data=out.read(2*1024*1024+1);need(len(data)<=2*1024*1024,'Command output bound');text=data.decode(errors='replace')
    if report:print(text[:8192],flush=True)
    print('COMMAND_RC='+str(p.returncode),flush=True);need(err is None,err);guard(mon);need(allow_failure or p.returncode==0,'Command failed '+str(args[0]));return p.returncode,text
def loadone(mon,n):
    if live(n):return
    v=MODS[n];need(all(available(d) for d in v['depends']),'Missing live dependency '+n)
    cmd(mon,['insmod',module_file(n)],25);need(live(n),'Module not Live '+n)
def env_after():
    need(read('/sys/block/mmcblk0boot1/force_ro')=='1','Boot1 RO changed')
    with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(hashlib.sha256(f.read(131072)).hexdigest()==ENV_SHA,'Saved environment differs')
def filejson(n,d):
    with (STAGE/n).open('x') as f:json.dump(d,f,indent=2,sort_keys=True);f.write('\n')
def wait_arm(mon):
    with (STAGE/'ready.tmp').open('x') as f:f.write('NETWORK_READY\n')
    os.link(STAGE/'ready.tmp',STAGE/'ready');end=time.monotonic()+120
    while not (STAGE/'arm').is_file():
        need(time.monotonic()<end,'No arm; nothing changed');pause(mon,.25)
    need(not (STAGE/'arm').is_symlink() and (STAGE/'arm').read_bytes()==b'NETWORK_ARM_ONCE\n','Arm mismatch')
'''
USB=r'''
def role_write(mon,key,value):
    need(key in ('id','b_sess') and value in ('0','1'),'Invalid role request');guard(mon);print('ROLE_WRITE '+key+'='+value,flush=True)
    # echo executes the actual sysfs FSM. A stuck kernel write is not retried.
    cmd(mon,['/bin/sh','-c','printf "%s\\n" "$1" > "$2"','role',value,str(ROLE/key)],30)
    r=roles();need(r[key]==value,'Role readback differs '+key);return r
def enum():
    out=[]
    for p in sorted(P('/sys/bus/usb/devices').glob('*')):
        if not (p/'idVendor').is_file() or not (p/'idProduct').is_file():continue
        v=read(p/'idVendor');d=read(p/'idProduct');need(re.fullmatch('[0-9a-f]{4}',v) and re.fullmatch('[0-9a-f]{4}',d),'USB ID parse');out.append({'path':p.name,'id':v+':'+d,'class':read(p/'bDeviceClass') if (p/'bDeviceClass').is_file() else None})
    return out
def eth_interfaces():
    out=[]
    for n in P('/sys/class/net').iterdir():
        p=n/'device';drv=p/'driver'
        if drv.is_symlink() and drv.resolve(strict=True).name=='smsc95xx':out.append(n.name)
    return sorted(out)
def usb_ports(rows,baseline,hub):
    # A single stable new USB device on a direct downstream hub port is
    # enumeration evidence, not a storage/HID functional test.
    before={x['path'] for x in baseline};new=[x for x in rows if x['path'] not in before and re.fullmatch(re.escape(hub)+r'\.[0-9]+',x['path'])];return new

def checksum(b):
    if len(b)%2:b+=b'\0'
    s=sum(struct.unpack('!%dH'%(len(b)//2),b));s=(s&0xffff)+(s>>16);s=(s&0xffff)+(s>>16);return (~s)&0xffff

def discover(mac,xid):
    bootp=struct.pack('!BBBBIHH4s4s4s4s16s64s128s',1,1,6,0,xid,0,0x8000,b'\0'*4,b'\0'*4,b'\0'*4,b'\0'*4,mac+b'\0'*10,b'\0'*64,b'\0'*128)
    body=bootp+b'\x63\x82\x53\x63'+b'\x35\x01\x01\x37\x03\x01\x03\x06\xff';body=body.ljust(300,b'\0')
    udp=struct.pack('!4H',68,67,8+len(body),0)+body
    ip=struct.pack('!BBHHHBBH4s4s',0x45,0,20+len(udp),xid&65535,0,64,17,0,b'\0'*4,b'\xff'*4);ip=ip[:10]+struct.pack('!H',checksum(ip))+ip[12:]
    return b'\xff'*6+mac+b'\x08\x00'+ip+udp

def offer(frame,mac,xid):
    if len(frame)<14+20+8+240 or frame[12:14]!=b'\x08\x00':return False
    if frame[:6] not in (mac,b'\xff'*6):return False
    p=14;ihl=(frame[p]&15)*4
    if frame[p]>>4!=4 or ihl<20 or frame[p+9]!=17 or len(frame)<p+ihl+8+240:return False
    if struct.unpack_from('!H',frame,p+6)[0]&0x3fff:return False
    end=p+struct.unpack_from('!H',frame,p+2)[0]
    if end>len(frame) or end<p+ihl+8+240:return False
    u=p+ihl;s,d,l,_=struct.unpack_from('!4H',frame,u)
    if (s,d)!=(67,68) or l<248 or u+l>end:return False
    b=frame[u+8:u+l]
    if b[:3]!=b'\x02\x01\x06' or struct.unpack_from('!I',b,4)[0]!=xid or b[28:34]!=mac or b[236:240]!=b'\x63\x82\x53\x63' or b[16:20]==b'\0'*4:return False
    i=240
    while i<len(b):
        t=b[i];i+=1
        if t==255:break
        if t==0:continue
        if i>=len(b):return False
        n=b[i];i+=1
        if i+n>len(b):return False
        if t==53 and n==1:return b[i]==2
        i+=n
    return False

def eth_test(mon,name):
    p=P('/sys/class/net')/name;need(re.fullmatch(r'[A-Za-z0-9_.-]{1,15}',name) is not None,'Interface name');was_up=bool(int(read(p/'flags'),16)&1);res={'interface':name,'carrier':False,'dhcp_offer':False,'lease_configured_by_trial':False}
    if not was_up:cmd(mon,['ip','link','set','dev',name,'up'],10)
    pause(mon,5);res['carrier']=(p/'carrier').is_file() and read(p/'carrier')=='1';print('ETH_CARRIER '+str(res['carrier']),flush=True)
    if res['carrier'] and ETHERNET_CABLE:
        mac=bytes.fromhex(read(p/'address').replace(':',''));need(len(mac)==6 and mac!=b'\0'*6 and not mac[0]&1,'Invalid MAC');xid=int.from_bytes(os.urandom(4),'big')
        with socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(0x0003)) as s:
            s.bind((name,0));s.settimeout(.25);s.send(discover(mac,xid));end=time.monotonic()+8
            while time.monotonic()<end:
                guard(mon)
                try:frame=s.recv(65536)
                except socket.timeout:continue
                if offer(frame,mac,xid):res['dhcp_offer']=True;break
        # DHCP DISCOVER only; never request a lease or configure an address.
    if not was_up:cmd(mon,['ip','link','set','dev',name,'down'],10)
    return res

def no_usb_mounts():
    for line in read('/proc/self/mountinfo').splitlines():
        fields=line.split();need(len(fields)>5,'Mountinfo parse failure')
        dev=P('/sys/dev/block')/fields[2]
        if dev.exists():
            need(re.search(r'/usb[0-9]+(?:/|$)',str(dev.resolve(strict=True))) is None,'Mounted USB storage; STOP without removal')

def host_phase(mon):
    check_services();need(roles()=={'state':'b_peripheral','id':'1','b_sess':'1','retry_disable':'0'} and read(UDC)=='configured' and not bound() and not live('xhci_exynos'),'Initial role changed')
    for n in ('smsc','smsc95xx'):need(not live(n),'Unexpected Ethernet module '+n)
    x=module_file('xhci_exynos');need(all(available(n) for n in MODS['xhci_exynos']['depends']),'xHCI dependencies not live')
    for p,v in ETH.items():
        need(ident(p)==v and mi(p,'name')==P(p).stem and mi(p,'vermagic')==MODS['xhci_exynos']['vermagic'],'Ethernet module identity differs '+p)
        deps=[n.replace('-','_') for n in mi(p,'depends').split(',') if n];need(all(n=='smsc' or available(n) for n in deps),'Ethernet dependency absent '+p)
    need(P('/dev/tty1').is_char_device(),'TTY1 status unavailable');wait_arm(mon);pause(mon,45)
    # Physical J1 removal is required by the board mux. Require the actual
    # disconnected UDC state before any host transition or driver activation.
    need(read(UDC)=='not attached' and roles()['id']=='1' and roles()['state'] in ('b_idle','b_peripheral'),'Micro-USB still connected or role changed; no Host write')
    tty('ACM disconnected. Loading reviewed host / Ethernet modules.')
    loadone(mon,'xhci_exynos');need(not bound(),'Unexpected xHCI device before role switch')
    for p in ETH:cmd(mon,['insmod',p],25);need(live(P(p).stem),'Ethernet module not Live')
    r=role_write(mon,'b_sess','0');need(r['state']=='b_idle' and r['id']=='1','Gadget stop not established')
    r=role_write(mon,'id','0');need(r['state']=='a_host' and r['b_sess']=='0','Host FSM failed');pause(mon,8);need(bound(),'Host platform driver not bound')
    baseline=enum();hubs=[x['path'] for x in baseline if x['id']=='0424:9514'];nets=eth_interfaces();filejson('host-baseline.json',{'role':roles(),'xhci_bound':bound(),'devices':baseline,'ethernet_interfaces':nets})
    result={'xhci_bound':bool(bound()),'lan9514_hub':len(hubs)==1,'npu_300c_5801':any(x['id']=='300c:5801' for x in baseline),'usb_external_ports':[], 'ethernet':None,'scope':'enumeration plus optional Ethernet DHCP response; no HID, storage, NPU computation or Internet qualification'}
    if EXTERNAL_DEVICE and len(hubs)==1:
        hub=hubs[0];used=set()
        for port in ('A1','A2'):
            tty('Connect the same data device to USB '+port+' now. Observe 25 seconds.');pause(mon,25);rows=enum();new=usb_ports(rows,baseline,hub);result['usb_external_ports'].append({'operator_port':port,'new':new,'unique_path':len(new)==1 and new[0]['path'] not in used})
            used.update(x['path'] for x in new)
            no_usb_mounts();tty('Remove external USB data device now.');pause(mon,15)
            need(not usb_ports(enum(),baseline,hub),'External data device still attached; no host removal')
    if len(nets)==1:result['ethernet']=eth_test(mon,nets[0])
    tty('Host test complete. Removing Host role; do NOT reconnect micro USB yet.');pause(mon,3)
    # Ensure external USB storage is not mounted. Do not unmount or erase it.
    no_usb_mounts()
    need(roles()['state']=='a_host' and roles()['id']=='0' and roles()['b_sess']=='0','Role changed during trial')
    r=role_write(mon,'id','1');need(r['state']=='b_idle' and not bound(),'Host teardown not established; do not reconnect')
    r=role_write(mon,'b_sess','1');need(r['state']=='b_peripheral' and r['id']=='1' and not bound(),'Gadget restore not established; do not reconnect');pause(mon,3)
    state();env_after();guard(mon);result['restore']=roles();result['same_boot']=BOOT;filejson('network-result.json',result)
    tty('USB-SAFE-RECONNECT. Remove HDMI and reconnect micro USB ACM now.');print('USB_HOST_TRIAL_AND_RESTORE_COMPLETE',flush=True)
'''
WIFI=r'''
def safe_dir(p):
    p=P(p);need(p.is_absolute(),'Directory must be absolute')
    for par in reversed(p.parents):
        if par==P('/'):continue
        need(not par.is_symlink(),'Unexpected path symlink '+str(par))
        if not par.exists():par.mkdir(mode=0o755)
        need(par.is_dir(),'Not directory '+str(par))
    need(not p.is_symlink(),'Unexpected path symlink '+str(p))
    if not p.exists():p.mkdir(mode=0o755)
    need(p.is_dir(),'Not directory '+str(p));return p

def firmware_package():
    need(ident(FW)==FW_ID,'Staged firmware identity differs');files={};total=0
    with tarfile.open(FW,'r:gz') as t:
        entries=t.getmembers();need(1<len(entries)<=513 and len(set(x.name for x in entries))==len(entries),'Firmware archive inventory')
        for x in entries:
            need(x.isfile() and 0<x.size<=16*1024*1024,'Unexpected tar member type/size');total+=x.size;need(total<=64*1024*1024,'Firmware expansion bound');need(x.name=='manifest.json' or re.fullmatch(r'vendor/etc/wifi/(?:mx140(?:_s61[12])?\.bin|mx140(?:_s61[12])?_[A-Za-z0-9_.+-]+\.hcf|slsi_reg_database\.bin|mx140(?:_s61[12])?/(?:conf|debug)/[A-Za-z0-9_./+-]+\.(?:hcf|bin))',x.name) is not None,'Unexpected firmware member');need(all(k not in ('.','..','') for k in x.name.split('/')),'Firmware path traversal');b=t.extractfile(x).read();need(len(b)==x.size,'Short firmware member');files[x.name]=b
    m=json.loads(files.pop('manifest.json'));need(m['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and m['runtime']=='NOT_RUN' and m['files']=={n:[len(v),hashlib.sha256(v).hexdigest()] for n,v in files.items()},'Firmware manifest differs')
    need(any(n in files for n in ('vendor/etc/wifi/mx140.bin','vendor/etc/wifi/mx140_s612.bin')) and any(n.endswith('.hcf') for n in files),'Firmware/HCF absent');return files

def wifi_phase(mon):
    check_services();need(roles()['state']=='b_peripheral' and roles()['id']=='1' and read(UDC)=='configured' and not bound(),'ACM not restored')
    for n in WLAN_ORDER:
        need(not live(n),'Unexpected preloaded wireless module '+n);module_file(n);need(all(d in WLAN_ORDER or available(d) for d in MODS[n]['depends']),'Unreviewed dependency missing '+n)
    need(not P('/sys/class/net/wlan0').exists() and not live('scsc_bt'),'Wireless already active; no repeat');need(shutil.which('iw') and shutil.which('ip'),'Wireless user tools missing')
    files=firmware_package();lib=P('/lib').resolve(strict=True);need(lib in (P('/lib'),P('/usr/lib')) and lib.is_dir(),'Unexpected /lib mapping')
    dest=P('/vendor/etc/wifi');link=lib/'etc/wifi';need(not os.path.lexists(dest) and not os.path.lexists(link),'Firmware destination already exists; no overwrite')
    # Validate before any mutation; new paths only, no RF settings, MAC,
    # config or firmware names modified. Keep files for loaded driver recovery.
    for p in (dest.parent,link.parent,lib/'firmware'):
        for q in [p]+list(p.parents):need(not q.is_symlink() and (not q.exists() or q.is_dir()),'Unsafe destination '+str(q))
    wait_arm(mon);guard(mon);safe_dir(dest);safe_dir(lib/'etc');safe_dir(lib/'firmware')
    for n,b in sorted(files.items()):
        p=P('/'+n);safe_dir(p.parent)
        with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
        need(ident(p)==[len(b),hashlib.sha256(b).hexdigest()],'Firmware readback '+n)
    os.symlink('/vendor/etc/wifi',link);need(link.is_symlink() and link.resolve(strict=True)==dest,'Firmware link differs');print('WLBT_NEW_FIRMWARE_PLACED '+str(len(files)),flush=True)
    for n in WLAN_ORDER:loadone(mon,n)
    pause(mon,5);need(P('/sys/class/net/wlan0').is_dir(),'wlan0 not registered')
    # Reference uses wlan0 up to start MX. Preserve driver recovery defaults,
    # no AP association, credentials, DHCP, DNS or network service changes.
    cmd(mon,['ip','link','set','dev','wlan0','up'],30);pause(mon,3)
    rc,text=cmd(mon,['iw','dev','wlan0','scan','passive'],45,allow_failure=True,report=False);count=len(re.findall(r'(?m)^BSS [0-9a-fA-F:]{17}\b',text));guard(mon)
    filejson('network-result.json',{'wlan0_present':True,'scan_rc':rc,'bss_count':count,'scan_data':'PASS' if rc==0 and count>0 else 'NOT_ESTABLISHED','association_data':'NOT_RUN','firmware_files':len(files),'bluetooth':'NOT_RUN','boot':BOOT});state();env_after();guard(mon);print('WLAN_SCAN_PHASE_COMPLETE',flush=True)
'''


# Separate, temporary USB-only trial. The original saved-profile entrypoint and
# its inputs are historical. Do not invoke its HDMI or WLAN paths over SSH.
USB_TRIAL = r'''
def ident(path):
    data = path.read_bytes()
    return [len(data), hashlib.sha256(data).hexdigest()]

def platform_ready():
    need(hashlib.sha256(read('/proc/sys/kernel/random/boot_id').encode()).hexdigest() == BOOT_SHA, 'boot')
    need(os.uname().release == REL, 'kernel')
    need(read('/sys/devices/system/cpu/online') == '0-7', 'cpu')
    need(read('/proc/sys/kernel/tainted') == '12288', 'taint')
    need(read('/sys/block/mmcblk0boot0/force_ro') == '1', 'boot0')
    need(read('/sys/module/ems/parameters/policy_failed') == 'N', 'ems')
    need(all(read('/sys/module/ems/parameters/' + n + '_ready') == 'Y'
             for n in ('scheduler', 'provider', 'tables')), 'ems_ready')
    check_services()
    env_after()
    no_usb_mounts()

def linked():
    platform_ready()
    need(read('/sys/class/net/wlan0/carrier') == '1', 'link')

def initial():
    need(roles() == dict(state='b_peripheral', id='1', b_sess='1', retry_disable='0'), 'role')
    need(not bound() and not enum(), 'existing_bus')

def detached(mon, expected):
    need(expected in ('not attached', 'default'), 'udc')
    for _ in range(6):
        initial()
        need(read(UDC) == expected, 'udc_changed')
        pause(mon, .25)

def topology(rows):
    roots = [x['path'][3:] for x in rows if re.fullmatch('usb[0-9]+', x['path'])
             and x['id'] == '1d6b:0002' and x['class'] == '09']
    hubs = [x['path'] for x in rows if x['id'] == '0424:9514' and x['class'] == '09'
            and any(x['path'] == b+'-1' for b in roots)]
    children = usb_ports(rows, [], hubs[0]) if len(hubs) == 1 else []
    return dict(roots=roots, hubs=hubs, children=children,
                candidate=[x['path'] for x in children if x['id'] == '300c:5801'])

def link_sample():
    # The controller may suspend without resetting the gadget's saved state.
    # Only sample in active peripheral mode. This never authorizes a role change.
    role = roles()
    need(role == dict(state='b_peripheral', id='1', b_sess='1', retry_disable='0'), 'sampling_role')
    udc = read(UDC)
    core = P('/sys/bus/platform/devices/13600000.dwc3')
    if not all(read(dev/'power/runtime_status') == 'active' for dev in (ROLE,core)):
        return udc, 'runtime_inactive'
    status = read('/sys/kernel/debug/usb/13600000.dwc3/link_state')
    need(re.fullmatch('[A-Za-z ]{1,32}',status), 'link_state_format')
    return udc, status

def ticket(path, proof):
    meta = path.lstat()
    need(stat.S_ISREG(meta.st_mode) and meta.st_uid >= 1000 and meta.st_nlink == 1
         and stat.S_IMODE(meta.st_mode) == 0o600 and meta.st_size == 64, 'ticket')
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as f:
        need(os.path.samestat(meta, os.fstat(fd)), 'ticket_changed')
        need(hashlib.sha256(f.read(65)).hexdigest() == proof, 'proof')
    need(0 <= time.time()-meta.st_mtime < 10, 'ticket_age')
    return meta

def verify_idle(mon):
    for _ in range(6):
        need(roles()==dict(state='b_idle',id='1',b_sess='0',retry_disable='0') and
             not bound() and not enum() and read(UDC)=='not attached', 'device_not_idle')
        pause(mon,.25)

def release_session(mon, first, deadline, sample):
    # Only end the peripheral session. This ticket cannot enable the host.
    second = TICKET.with_name(TICKET.name+'-host')
    need(not os.path.lexists(second), 'premature_host')
    need(sample==('configured','Suspend'), 'missing_suspend')
    for _ in range(6):
        initial()
        need(link_sample()==sample and not live('xhci_exynos'), 'resume_or_driver')
        pause(mon,.25)
    guard(mon)
    need(time.monotonic()<deadline and 0<=time.time()-first.st_mtime<15 and
         read('/sys/class/net/wlan0/carrier')=='1' and link_sample()==sample, 'release_stale')
    r=role_write(mon,'b_sess','0')
    need(r['id']=='1' and r['state']=='b_idle','device_stop')
    verify_idle(mon)
    need(not os.path.lexists(second), 'premature_host')
    print('USB_DEVICE_IDLE',flush=True)
    end=min(deadline,time.monotonic()+90)
    while not os.path.lexists(second) and time.monotonic()<end:
        pause(mon,.25)
    if time.monotonic()>=end:
        verify_idle(mon)
        role_write(mon,'b_sess','1')
        pause(mon,3)
        initial()
        print('USB_RESTORED_NO_HOST',flush=True)
        return False
    host=ticket(second,HOST_PROOF)
    linked()
    verify_idle(mon)
    loadone(mon,'xhci_exynos')
    verify_idle(mon)
    need(time.monotonic()<end and 0<=time.time()-host.st_mtime<15 and
         read('/sys/class/net/wlan0/carrier')=='1','host_stale')
    return True

def cycle(mon):
    linked()
    initial()
    need(not live('xhci_exynos') and read(UDC) == 'configured', 'start')
    module_file('xhci_exynos')
    need(all(live(n) for n in MODS['xhci_exynos']['depends']), 'dependencies')
    guard(mon)
    sample = link_sample()
    need(sample == ('configured','On'), 'initial_link')
    print('USB_LINK', *sample, flush=True)
    print('USB_READY', flush=True)
    deadline = time.monotonic() + 600
    while not os.path.lexists(TICKET):
        need(time.monotonic() < deadline, 'expired')
        pause(mon, .5)
        current = link_sample()
        if current != sample:
            print('USB_LINK', *current, flush=True)
            sample = current
    need(time.monotonic() < deadline, 'expired')
    meta = ticket(TICKET,PROOF)
    linked()
    if HOST_PROOF is not None:
        if not release_session(mon,meta,deadline,sample):return
        need(read(UDC)=='not attached' and roles()==dict(state='b_idle',id='1',b_sess='0',retry_disable='0'),'host_interlock')
    else:
        udc = read(UDC)
        detached(mon, udc)
        loadone(mon, 'xhci_exynos')
        detached(mon, udc)
        need(0 <= time.time()-meta.st_mtime < 15, 'stale')
        need(read('/sys/class/net/wlan0/carrier') == '1', 'lost_link')
        r = role_write(mon, 'b_sess', '0')
        need(r['state']=='b_idle' and r['id']=='1' and not bound(), 'gadget_stop')
    r = role_write(mon, 'id', '0')
    need(r['state']=='a_host' and r['b_sess']=='0', 'host')
    pause(mon, 8)
    drivers = bound()
    rows = enum()
    filejson('host.json', dict(devices=rows, drivers=drivers, role=roles()))
    for row in rows:
        print('USB_DEVICE',row['path'],row['id'],row['class'],flush=True)
    result = topology(rows)
    print('USB_ENUM', len(drivers), json.dumps(result, sort_keys=True), flush=True)
    no_usb_mounts()
    need(roles() == dict(state='a_host',id='0',b_sess='0',retry_disable='0'), 'host_changed')
    r = role_write(mon, 'id', '1')
    need(r['state']=='b_idle' and not bound() and not enum(), 'host_stop')
    r = role_write(mon, 'b_sess', '1')
    pause(mon, 3)
    initial()
    linked()
    guard(mon)
    print('USB_RESTORED', flush=True)

def position_monitor(mon, *, anchor=None):
    # This historical journal snapshot only authorizes the start cursor of
    # a new observation. No gap can be repaired during the trial.
    need(BOOT_SHA == 'f0099aa4400f5f374f1728ed41b42af2e847b2d2b39ac0c42cf70ef484333846', 'unreviewed_boot')
    path = P('/usr/local/libexec/e850-wlan-boot.py')
    code = path.read_bytes()
    need(hashlib.sha256(code).hexdigest() == '374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14', 'health_version')
    health = {'__name__':'usb_health'}
    exec(compile(code,str(path),'exec'),health)
    archive = P('/run/e850-platform-startup.kmsg').read_bytes()
    need(hashlib.sha256(archive).hexdigest() == '9714a51b29f5ea2f4123c993515f258700d8cc6686b7ac5cd8180b33f68e20ff', 'boot_archive')
    event, = re.findall(rb'(?m)^4,1248,\d+,-;dwmmc_exynos 12100000\.dwmmc0: Unexpected interrupt latency\n(?: .*\n)*', archive)
    need(health['early_storage_event'](event,archive[:archive.index(event)],archive), 'storage_history')
    raw = subprocess.check_output(['journalctl','-b','-k','--no-pager','-o','json'],timeout=6)
    rows = [json.loads(x) for x in raw.splitlines()[:4796]]
    fields = [[r['_SOURCE_MONOTONIC_TIMESTAMP'],r['PRIORITY'],r['MESSAGE']] for r in rows]
    digest = hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest()
    need(digest == '4a7fc944e73dfd76bbcfcd40f30a2132f28284570dc450b942f53053393a55a1','journal_identity')
    progress = 0
    for i,(stamp,level,message) in enumerate(fields):
        body = message.replace('\n',r'\x0a').encode()
        need(not health['STORAGE_FAULT'].search(body), 'storage')
        if i == 1248:
            need(body == health['LATENCY'], 'storage_device')
        elif int(level) <= 2 or FAULT.search(body):
            need(2164 <= i <= 2307 and int(level) == 0 and not FAULT.search(body)
                 and health['WLBT_APM_PROGRESS'].fullmatch(body), 'prior_fault')
            progress += 1
    need(progress == 75, 'apm_count')
    last = None
    lost = False
    until = time.monotonic()+4
    while time.monotonic()<until:
        try:
            rec = os.read(mon.fd,65536)
        except BrokenPipeError:
            need(not lost and (last == 812 or (last is None and anchor is not None)), 'unexpected_history_gap')
            lost = True
            continue
        level,n,stamp = map(int,rec.split(b',',3)[:3])
        if anchor is not None and last is None:
            need(n == 0 or 3664 <= n < 4795, 'history_start')
        if anchor is not None and n == 4795:
            need(hashlib.sha256(rec).hexdigest() == anchor, 'history_anchor')
        need(0 <= n <= 4795 and (last is None or n == last+1 or
             (lost and last == 812 and 3664 <= n < 4795)), 'history_boundary')
        need((stamp,level % 8) == tuple(map(int,fields[n][:2])), 'history_mismatch')
        last = n
        if n == 4795:
            mon.last = n
            mon.drain()
            print('USB_CURSOR',n,mon.last,progress,flush=True)
            return
    raise RuntimeError('history_timeout')

def lan_history_window(mon, rows):
    # This independently preserved boot window has two known ring overruns.
    # Require journal and raw startup agreement on the entire window, including
    # the intermediate record. Never consume a gap in the new live stream.
    raw=subprocess.check_output(['journalctl','-b','-k','--no-pager','-o','json'],timeout=6)
    data=[json.loads(line) for line in raw.splitlines()[:2347]]
    fields=[[v['_SOURCE_MONOTONIC_TIMESTAMP'],v['PRIORITY'],v['MESSAGE']] for v in data]
    need(hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest()=='7e4661a24db9a0f7b5f3184637cefa826bb52abfe50b7ce8c1a37200df486395','journal_identity')
    senders=[[d.get('SYSLOG_IDENTIFIER'),d.get('SYSLOG_PID')] for d in data]
    need(hashlib.sha256(json.dumps(senders,separators=(',',':')).encode()).hexdigest()=='e54bdf36211cd547de9ea5fba5d3df737fbb83d4c48487f96c885433f9102d7e','journal_senders')
    need(len(rows)==1997,'archive_size')
    for i in range(442,len(rows)):
        hdr,_,body=rows[i].partition(b';')
        level,n,stamp=map(int,hdr.split(b',')[:3])
        actual=body.split(b'\n',1)[0].decode()
        expected=fields[i][2]
        if actual!=expected and i>1150:
            ident,pid=senders[i]
            need(ident and pid,'journal_sender')
            if i in (1218,1219,1222):
                expected=expected.replace('\\','\\x5c')
            expected=ident+'['+pid+']: '+expected
        need(n==i and [str(stamp),str(level%8),actual]==fields[i][:2]+[expected],'journal_overlap')
    verify_lan_window(mon,rows)

def verify_lan_window(mon,rows):
    rec=os.read(mon.fd,65536)
    need(rec==rows[442],'window_start')
    for left in (442,812):
        try:
            os.read(mon.fd,65536)
        except BrokenPipeError:
            pass
        else:
            raise RuntimeError('window_changed')
        rec=os.read(mon.fd,65536)
        right=int(rec.split(b',',2)[1])
        need((right==812 if left==442 else 1043<=right<len(rows)) and rows[right]==rec,'window_boundary')
        print('USB_ARCHIVE_WINDOW',left+1,right-1,flush=True)
    for i in range(right+1,len(rows)):
        need(os.read(mon.fd,65536)==rows[i],'window_tail')
    mon.last=len(rows)-1

def lan_cursor(mon):
    """New stream after RAM boot. Require exact raw overlap with startup."""
    need(BOOT_SHA=='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0','lan_boot')
    path=P('/usr/local/libexec/e850-wlan-boot.py')
    code=path.read_bytes()
    need(hashlib.sha256(code).hexdigest()=='374038a9966d5b42fe1f5d97d1258d058c829a622e11785509c63901eb385e14','health_version')
    h={'__name__':'usb_health','__file__':str(path)}
    exec(compile(code,str(path),'exec'),h)
    raw=P('/run/e850-platform-startup.kmsg').read_bytes()
    need(hashlib.sha256(raw).hexdigest()=='9fa2c3b03a9c3eb6c285d15a1d6408a2136ddb5093bc2adc231b069d8f3347a7','archive')
    need(h['root_healthy']() and not h['STORAGE_FAULT'].search(raw),'storage')
    rows=re.split(rb'(?m)(?=^\d+,\d+,\d+,[^;\n]+;)',raw)[1:]
    need(1248<len(rows)<2164 and b''.join(rows)==raw,'archive range')
    need(h['early_storage_event'](rows[1248],b''.join(rows[:1248]),raw),'storage_history')
    for n,b in enumerate(rows):
        need(int(b.split(b',')[1])==n and (n==1248 or
             (int(b.split(b',')[0])%8>2 and not FAULT.search(b.partition(b';')[2]))),'startup_fault')
    lan_history_window(mon,rows)
    seen=[]
    until=time.monotonic()+6
    while time.monotonic()<until:
        rec=os.read(mon.fd,65536)
        level,n,stamp=map(int,rec.split(b',',3)[:3])
        need(n==mon.last+1,'gap')
        mon.last=n
        if n<len(rows):
            need(rec==rows[n],'archive_overlap')
        else:
            body=rec.partition(b';')[2]
            need(not FAULT.search(body) and not h['STORAGE_FAULT'].search(body),'prior_fault')
            if level%8<=2:
                need(2164<=n<=2264 and level==0 and h['WLBT_APM_PROGRESS'].fullmatch(body.removesuffix(b'\n')),'diagnostic')
                seen.append(n)
            rows.append(rec)
        if n==2346:
            need(len(seen)==75 and seen[0]==2164 and seen[-1]==2264,'progress')
            need(hashlib.sha256(b''.join(rows)).hexdigest()=='afea991a81740f2670ae457ff5f9cd59fbae0b97d89b9690edbd64cdc0806346','full_stream')
            need(hashlib.sha256(b''.join(rows[284:])).hexdigest()=='bd07d8fc556ec69f367d4613bc051513f2cea04669a1dfabb3169af47d19ed65','prior_stream')
            mon.drain()
            print('OBS=cursor:2346:'+str(mon.last),flush=True)
            return h
    raise RuntimeError('cursor_timeout')

def run_trial():
    mon = KernelMonitor()
    try:
        if BOOT_SHA=='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0':
            lan_cursor(mon)
        else:
            position_monitor(mon)
        cycle(mon)
    finally:
        mon.close()
'''


LAN_AUTH = r'''
def resume_auth():
    mon=KernelMonitor()
    try:
        h=lan_cursor(mon)
        platform_ready()
        initial()
        need(read(UDC)=='configured','acm')
        def unit(n):
            return subprocess.check_output(['systemctl','show','-p','ActiveState','--value',n],text=True,timeout=3).strip()
        service='wpa_supplicant@wlan0.service'
        need(unit(service)=='inactive' and unit('e850-wifi.service')=='failed' and
             unit('systemd-networkd.service')=='active','unit')
        log=subprocess.check_output(['journalctl','-b','-u','e850-wifi','-o','cat','--no-pager'],text=True,timeout=5)
        need([l for l in log.splitlines() if l.startswith('WLAN_BOOT_STOP')]==['WLAN_BOOT_STOP thermal state LITTLE0'],'reason')
        need(file_mode(P('/etc/wpa_supplicant/wpa_supplicant-wlan0.conf'),0o600),'profile')
        dhcp=P('/etc/systemd/network/20-wlan0.network')
        need(file_mode(dhcp,0o644) and digest(dhcp)==h['DHCP_SHA'],'dhcp')
        iface=P('/sys/class/net/wlan0')
        need(read(iface/'flags')=='0x1003' and read(iface/'carrier')=='0' and
             read('/sys/module/scsc_mx/parameters/disable_recovery_handling')=='1','interface')
        need(all(live(n) for n in h['MODULES']),'drivers')
        ctl,=list(P('/proc/driver').glob('mxman_ctrl*/mx_panic'))
        need(file_mode(ctl,0o600),'panic')
        h['firmware']()
        reg=command(['/usr/sbin/iw','reg','get'],mon)
        need('country 00: DFS-UNSET' in reg and '(2402 - 2472 @ 40), (N/A, 20), (N/A)' in reg,'regulatory')
        phy=(iface/'phy80211').resolve(strict=True).name
        need(re.fullmatch(r'phy[0-9]+',phy),'phy')
        freq=command(['/usr/sbin/iw','phy',phy,'info'],mon)
        need([s.strip() for s in freq.splitlines() if '2412 MHz' in s]==['* 2412 MHz [1] (20.0 dBm)'],'channel')
        for i in range(4):
            temps()
            mon.drain()
            time.sleep(.5)
        temps()
        need(h['root_healthy'](),'storage')
        print('OBS=auth_ready',flush=True)
        command(['systemctl','--no-block','start',service],mon)
        print('OBS=auth_requested',flush=True)
    finally:
        mon.close()
'''

def usb_trial(boot_sha, token, proof, *, auth_only=False, host_proof=None):
    """Assemble the reviewed one-boot worker. No device I/O on the host."""
    need(all(re.fullmatch('[a-f0-9]{64}', s) for s in (boot_sha, proof))
         and re.fullmatch('[a-f0-9]{12}', token), 'Invalid trial parameters')
    path = Path(__file__).resolve().parent/'wlan-boot/e850-wlan-boot.py'
    safety = checked(path, 'cb142503bc665c18335f066397b3384eb43bdb9734eef52265cf745c6ae380a7', 65536).decode()
    # Transfer the shared safety functions only. No installed service changes.
    safety = safety[:safety.index('def firmware():')]
    if host_proof is not None:
        need(not auth_only and re.fullmatch('[a-f0-9]{64}',host_proof) and host_proof!=proof
             and boot_sha=='ff3b938775ab222356950b0b39857def782b7f2bb3c4456fc23dcaf3b067daf0','two-stage scope')
    params = dict(REL=REL, BOOT_SHA=boot_sha, PROOF=proof, TOKEN=token, HOST_PROOF=host_proof,
                  ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e',
                  MODS={'xhci_exynos':dict(path='kernel/drivers/usb/host/xhci-exynos.ko',
                        bytes=521464, sha256='2e68c2fca0f55b056032e9d9b2bcbad062a5dd37c0426896344298e21f8dffbb',
                        depends=['dwc3_exynos_usb','phy_exynos_usbdrd_super','exynos_cpupm'],
                        vermagic=REL+' SMP preempt mod_unload modversions aarch64')})
    src = safety + '\n'.join(k+'='+repr(v) for k,v in params.items()) + '\n'
    src += """P=Path
need=require
temps=temperature
STAGE=P('/run/e850-usb-'+TOKEN)
TICKET=P('/dev/shm/e850-usb-'+TOKEN)
FAULT=re.compile(FAULT.pattern+rb'|OTG SM: cannot|cannot add xhci|failed to turn Vbus|host controller not responding|HC died|I/O error|MXMAN.*(?:panic|failure)',re.I)
"""
    src += COMMON[:COMMON.index('def wait_arm')]
    src += USB[:USB.index('def eth_interfaces')] + USB[USB.index('def usb_ports'):USB.index('def checksum')]
    src += USB[USB.index('def no_usb_mounts'):USB.index('def host_phase')] + USB_TRIAL
    if auth_only:
        src=src[:src.index('def cmd(mon,')] + src[src.index('def env_after('):src.index('def filejson(')] + src[src.index('def enum('):src.index('def usb_ports(')] + src[src.index('def no_usb_mounts('):src.index('def detached(')] + src[src.index('def lan_history_window('):src.index('def run_trial(')]
        src+=LAN_AUTH+"\nif __name__=='__main__': resume_auth()\n"
        need(not any(op in src for op in ('insmod','role_write','cycle(','loadone(')), 'auth operation scope')
    else:
        src += "\nif __name__=='__main__': run_trial()\n"
    compile(src, 'usb-trial', 'exec')
    return src.encode()


def source(f,promote,base,expected,mf,required,manifest,prof,k,core,mods,wlan,mode,external=False,cable=False):
    promote.LAST=len(base.records(k[:core[0]]))-1;promote.KMSG_SHA=core[1]
    s=f.saved_guard(promote,base,expected,mf,required,manifest,prof,k,BOOT).decode()
    vals={'MODS':mods,'WLAN_ORDER':wlan,'ETH':ETH,'FW':FW,'FW_ID':FW_ID,'EXTERNAL_DEVICE':external,'ETHERNET_CABLE':cable}
    code=''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+COMMON+(USB if mode=='usb' else USB.split('def host_phase(mon):',1)[0]+WIFI)
    # WLAN uses common role helpers, not USB role-write path in its invocation.
    if mode=='wifi':code=''.join(n+'='+repr(v)+'\n' for n,v in vals.items())+COMMON+WIFI
    code+="\nFAULT += r'|OTG SM: cannot|cannot add xhci|failed to turn Vbus|host controller not responding|HC died|firmware panic|MX firmware panic|MXMAN.*(?:panic|failure)'\n"
    s=f.once(s,'\nstate();mon=Monitor()','\n'+code+'\nstate();mon=Monitor()')
    s=f.once(s,"    state();mon.drain();print('OV_SAVED_PREBOOT_GUARD_PASS',flush=True)","    state();mon.drain();"+('host_phase(mon)' if mode=='usb' else 'wifi_phase(mon)'))
    compile(s,'network target '+mode,'exec');return s.encode()

def launch(q,stage,unit,src):
    a=stage+'/resume-run.py';b=stage+'/network-worker.py';t=q(f'test -f {a} && test ! -e {b} && mv -n {a} {b} && test ! -e {a} && sha256sum {b}',45);need(re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',t)==[sha(src)],'Worker source differs')
    t=q(f'systemd-run --unit={unit} --no-block --property=Type=oneshot --property=RemainAfterExit=yes --property=TimeoutStartSec=infinity --property=StandardOutput=append:{stage}/worker.log --property=StandardError=inherit /usr/bin/python3 -I {b}; r=$?; echo NETWORK_LAUNCH_RC=$r',45);need(re.findall(r'(?m)^NETWORK_LAUNCH_RC=(\d+)\s*$',t)==['0'],'Detached launch failed')
    t=q(f'for i in $(seq 1 45); do if test -f {stage}/ready; then cat {stage}/ready; break; fi; sleep 1; done',60);need(t.splitlines().count('NETWORK_READY')==1,'Worker did not reach ready; no arm')
def arm(q,stage):
    t=q(f'( umask 077; set -C; printf "%s\\n" NETWORK_ARM_ONCE > {stage}/arm.tmp ) && ln {stage}/arm.tmp {stage}/arm && cat {stage}/arm',30);need(t.splitlines().count('NETWORK_ARM_ONCE')==1,'Arm acknowledgement unknown; no retry')
def collect(q,promote,e,off,stage,unit,dest,env,success_marker):
    t=q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30);(dest/'unit-status.txt').write_text(t);st=off.status(t);need(off.terminal(st),'Worker still running/unknown; no further operation');ok=st=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'}
    for n in ('worker.log','kernel.kmsg','boot1-env.bin','network-result.json','host-baseline.json'):
        t=q(f'if test -f {stage}/{n}; then stat -c %s {stage}/{n}; sha256sum {stage}/{n}; else echo NETWORK_FILE_ABSENT; fi',30)
        if 'NETWORK_FILE_ABSENT' in t.splitlines():continue
        sizes=re.findall(r'(?m)^(\d+)\s*$',t);hs=re.findall(r'(?m)^([0-9a-f]{64})\s+\S+\s*$',t);need(len(sizes)==len(hs)==1 and 0<int(sizes[0])<=8*1024*1024,'Evidence metadata '+n);promote.read_file(e,q,stage+'/'+n,dest/n,int(sizes[0]),hs[0])
    need(ok,'Worker STOP; see log; no retry');need((dest/'boot1-env.bin').read_bytes()==env and success_marker in (dest/'worker.log').read_text().splitlines(),'Worker/env completion proof missing');return json.loads((dest/'network-result.json').read_text())

def session(result,log):
    raw=checked(P/READYZIP,READY_SHA,10000);powraw=checked(P/POWER,POWER_SHA,300000);k,core,mods,wlan=inputs(raw,powraw,checked(P/GRAPH,GRAPH_SHA,4*1024*1024));ready=load(READY_HELPER,READY_HELPER_SHA);ready.inputs(checked(P/SOURCE,SOURCE_SHA,600000),powraw)
    power=load(POWER_HELPER,POWER_HELPER_SHA);b,off,h,ov,f,ctx,oldk,ops=power.context();z,promote,ins,x,mf,new,env=ctx;t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k0=z;base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    need(all(manifest.get(n)==v for n,v in ETH.items()) and manifest.get(FW)==FW_ID,'Staged candidates changed');a.LOG=log;a.host_guard();r20.uart_preflight(ctl,a);q=lambda c,t=45:m.query(a,c,t);need(f.native(m,a,d,expected)==BOOT,'Saved boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d)
    note('Use a USB-A data cable/phone or other known safe data device only if available. No keyboard required. Ethernet cable to a router with DHCP is optional. Keep USB-A ports empty initially. Use a phone in normal USB data mode if available; do not attach mass storage or powered USB hubs.')
    external=input('Optional external USB device available? type DEVICE or Enter to skip: ').strip()=='DEVICE';cable=input('Ethernet cable connected to a DHCP-capable LAN? type LAN or Enter to skip data probe: ').strip()=='LAN'
    need(ov.confirm('USB-NETWORK','Confirm independent DC power, cooling, physical recovery, FTDI connected, Minicom closed, initial ACM connected, HDMI monitor ready. Authorize one temporary USB role cycle, reviewed xHCI/Ethernet module loads and optional DHCP DISCOVER (no lease/config), no reboot. Disconnect micro USB only on NOW; reconnect ONLY when HDMI displays USB-SAFE-RECONNECT.'),'USB approval absent')
    stage='/run/'+result.name+'-usb';unit=result.name+'-usb.service';dest=result/'usb';dest.mkdir();src=source(f,promote,base,expected,mf,required,manifest,prof,k,core,mods,wlan,'usb',external,cable);jwrite(dest/'plan.json',{'source':sha(src),'external':external,'lan':cable,'boot':BOOT});r15.stage_runner(e,q,stage,src);launch(q,stage,unit,src)
    try:arm(q,stage)
    except Exception:
        note('ARM UNKNOWN. No retry; keep independent power. Do not reconnect if already detached unless USB-SAFE-RECONNECT is visible.');raise
    note('NOW remove micro USB ACM and connect HDMI; keep DC power and FTDI. Watch for cues on tty1. No keyboard needed. Do NOT reconnect before USB-SAFE-RECONNECT.')
    need(input('Only after HDMI says USB-SAFE-RECONNECT: remove HDMI, reconnect micro USB; type ACM-READY. If no cue or fault, type STOP (do NOT reconnect): ').strip()=='ACM-READY','No confirmed safe reconnect; preserve state')
    need(f.native(m,a,d,expected)==BOOT,'Boot changed; no further operation');usb=collect(q,promote,e,off,stage,unit,dest,env,'USB_HOST_TRIAL_AND_RESTORE_COMPLETE');k2=(dest/'kernel.kmsg').read_bytes();need(k2.startswith(k),'USB log prefix differs');base.records(k2);ctl.samples(m,a,d);ctl.faults(m,a,d)
    note('USB/Ethernet/NPU trial result '+json.dumps(usb,sort_keys=True));note('Next independent phase: WLAN firmware + passive scan. This does not pair Bluetooth or change network credentials/routes.')
    if not ov.confirm('WIFI-SCAN','Authorize new-only firmware placement from the exact recovered board archive, reviewed WLAN dependencies and one passive AP scan. Keep ACM and physical recovery. Firmware remains for live driver; no BT, no auto boot service, no reboot. Enter to skip.'):
        jwrite(result/'wireless-status.json',{'status':'SKIPPED_BY_OPERATOR'});return
    stage='/run/'+result.name+'-wifi';unit=result.name+'-wifi.service';dest=result/'wifi';dest.mkdir();src=source(f,promote,base,expected,mf,required,manifest,prof,k2,core,mods,wlan,'wifi');jwrite(dest/'plan.json',{'source':sha(src),'boot':BOOT});r15.stage_runner(e,q,stage,src);launch(q,stage,unit,src);arm(q,stage)
    # Bounded observation; no repeat, cancellation or kill of in-progress probes.
    end=time.monotonic()+210
    while time.monotonic()<end:
        t=q(f'systemctl show {unit} -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus',30)
        if off.terminal(off.status(t)):break
        time.sleep(5)
    w=collect(q,promote,e,off,stage,unit,dest,env,'WLAN_SCAN_PHASE_COMPLETE');need((dest/'kernel.kmsg').read_bytes().startswith(k2),'WLAN log prefix differs');need(f.native(m,a,d,expected)==BOOT,'Boot changed');ctl.samples(m,a,d);ctl.faults(m,a,d);note('WLAN result '+json.dumps(w,sort_keys=True))

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');result=P/('e850-network-functional-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve state, no retry/reset';note(msg);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.rglob('*')):
            if p.is_file() and not p.is_symlink():z.write(p,p.relative_to(result).as_posix())
    with zipfile.ZipFile(out) as z:need(z.testzip() is None,'Result CRC')
    note('UPLOAD: '+str(out));return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:note('STOP: '+str(ex));sys.exit(1)

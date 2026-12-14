#!/usr/bin/env python3
"""Read-only prerequisites for a detached USB Host trial; no role writes or loads."""
import hashlib,io,json,os,re,shlex,sys,time,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
SOURCE='e850-remaining-runtime-inputs-1tdrdnnz.zip'; SOURCE_SHA='c1a2f94e99372cc79e5e3671efa383db76f39b7dbb1f9320ada9c9ff64f35228'
POWER='e850-autonomous-hdmi-power-20261214-125343-ffe3c2.zip'; POWER_SHA='5da2cc1cb3be30bf05478a8e6e0b28a146fd4b88ff4e4553497a24acb4eaa74d'
HELPER='e850-autonomous-hdmi-power.py'; HELPER_SHA='ff3341a092cad4948f75f27578f2c7e51be16a4c67fb3ae3557c4a97df531d70'
BOOT='fbfe06e8-c234-43cc-a10b-9bd4b3795326'
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'SHA differs '+p.name);return b
def inputs(source,power):
    need(sha(source)==SOURCE_SHA and sha(power)==POWER_SHA,'Prior evidence identity differs')
    with zipfile.ZipFile(io.BytesIO(source)) as z:
        m=json.loads(z.read('manifest.json')); names=z.namelist()
        need(len(names)==71 and len(set(names))==71 and set(names)==set(m['files'])|{'manifest.json'} and z.testzip() is None,'Source archive inventory/CRC')
        need(set(m['sections'])=={'usb_host','reference_usb_dvs'} and all(s['status']=='SOURCE_CAPTURED' for s in m['sections'].values()),'Source section incomplete')
        need(all([len(z.read(n)),sha(z.read(n))]==v for n,v in m['files'].items()),'Member identity differs')
    with zipfile.ZipFile(io.BytesIO(power)) as z:
        need(z.testzip() is None,'Power archive CRC');a=json.loads(z.read('acceptance.json'))
        need(a['boot']==BOOT and a['saved_profile_boot']==a['autonomous_core_and_bridge']==a['physical_hdmi']=='PASS','Previous POWER gate absent')
ROLE=r'''
import json,pathlib,os
p=pathlib.Path('/sys/bus/platform/devices/13600000.usb')
def read(p):
    try:return p.read_text().strip()
    except OSError:return None
r={n:read(p/n) for n in ('state','id','b_sess','retry_disable')}
r['driver']=os.path.realpath(str(p/'driver')) if (p/'driver').is_symlink() else None
r['dt_dr_mode']=read(p/'of_node/dwc3/dr_mode')
r['udc']=[{'name':x.name,'state':read(x/'state')} for x in sorted(pathlib.Path('/sys/class/udc').glob('*'))]
r['xhci_bound']=[x.name for x in sorted(pathlib.Path('/sys/bus/platform/drivers/xhci-hcd-exynos').glob('*')) if x.is_symlink() and x.name!='module']
r['xhci_module_loaded']=pathlib.Path('/sys/module/xhci_exynos').exists()
r['boot']=read(pathlib.Path('/proc/sys/kernel/random/boot_id'))
print('USB_ROLE_JSON '+json.dumps(r,sort_keys=True))
'''
TOOLS=r'''
import json,shutil,subprocess,pathlib,os
r={'tools':{n:shutil.which(n) for n in ('modinfo','modprobe','lsusb','ip','iw','wpa_supplicant','bluetoothctl','ping')},'modules':{},'release':os.uname().release}
for n in ('xhci_exynos','smsc','smsc95xx','scsc_mx','scsc_wlan','scsc_bt'):
    r['modules'][n]={}
    for field in ('filename','vermagic','depends'):
        if r['tools']['modinfo']:
            x=subprocess.run(['modinfo','-F',field,n],capture_output=True,text=True,timeout=4);r['modules'][n][field]={'rc':x.returncode,'value':x.stdout.strip()[:2048],'error':x.stderr.strip()[:512]}
print('USB_TOOLS_JSON '+json.dumps(r,sort_keys=True))
'''
def command(src):
    compile(src,'target read-only query','exec');cmd='python3 -I -c '+shlex.quote(src);need(len(cmd.encode())<3000,'Query length bound');return cmd
def row(t,label):
    rows=[l[len(label)+1:] for l in t.splitlines() if l.startswith(label+' ')];need(len(rows)==1,'Expected unique '+label);v=json.loads(rows[0]);need(isinstance(v,dict),'Unexpected JSON type');return v
def session(result,log):
    inputs(checked(P/SOURCE,SOURCE_SHA,600000),checked(P/POWER,POWER_SHA,300000))
    a0=types.ModuleType('verified_power');a0.__file__=str(P/HELPER);exec(compile(checked(P/HELPER,HELPER_SHA,65536),a0.__file__,'exec'),a0.__dict__)
    b,off,h,ov,f,ctx,k,ops=a0.context();z,promote,ins,x,mf,new,env=ctx
    base,r20,probe,resume,ctl,e,rr,m,kit,d,a,bb,default,saved,expected,deploy,required=x
    a.LOG=log;a.host_guard();need(f.native(m,a,d,expected)==BOOT,'Saved boot changed')
    q=lambda c,t=45:m.query(a,c,t)
    role=row(q(command(ROLE),45),'USB_ROLE_JSON');need(role.get('boot')==BOOT,'Role query boot changed')
    tools=row(q(command(TOOLS),100),'USB_TOOLS_JSON')
    need(f.native(m,a,d,expected)==BOOT,'Post-query boot changed')
    report={'scope':'READ_ONLY_PREREQUISITES_NOT_HOST_FUNCTIONAL_TEST','role':role,'tools':tools}
    (result/'usb-host-ready.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('USB role inputs collected; no role transition performed',flush=True)
def main():
    need(os.geteuid()!=0 and sys.argv[1:]==[],'Run as ordinary WSL user, no arguments')
    result=P/('e850-usb-host-ready-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());result.mkdir();rc=0
    with (result/'session.log').open('xb') as log:
        try:session(result,log)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve current state';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    out=result.with_suffix('.zip')
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(result.iterdir()):
            if p.is_file() and not p.is_symlink():z.write(p,p.name)
    with zipfile.ZipFile(out) as z:need(z.testzip() is None,'Archive CRC')
    print('UPLOAD:',out,flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

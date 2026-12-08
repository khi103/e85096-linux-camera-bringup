#!/usr/bin/env python3
"""STEP36: install r3 Image, matching modules, early RTC and signed regdb side by side."""
import hashlib, importlib.util, inspect, os, re, subprocess, sys, tempfile, time
from pathlib import Path
P=Path('/mnt/c/Users/Public')
B=Path.home()/'soc-project/linux510-out-base'
W=B/'r3-regdb-6eyv3jp4'
OLD='5.10.157-debian-r2-g3b6b9ca51034-dirty'
REL=OLD.replace('-r2-','-r3-')
HASHES={'.config':'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777','arch/arm64/boot/Image':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1','Module.symvers':'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6','modules.order':'8eec9c696ecc384f4ca9e4347af4dd3ef439b055c57a7c2cc4656fe081e52098'}
EARLY='647a06150171801ac5368a98feafb3aee2bfe6d8f1b365cdb0938cbde4451742'
FW={'regulatory.db':'2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b','regulatory.db.p7s':'c941c08f51c93e46722293b85631604c3740d86c3de0c75f79aef50d2e919179'}

def need(ok,msg):
    if not ok:raise RuntimeError(msg)

def replace(s,old,new):
    need(s.count(old)==1,'Unexpected verified template: '+old[:80]);return s.replace(old,new)

def load():
    p=P/'e850-r2-install.py'
    need(hashlib.sha256(p.read_bytes()).hexdigest()=='72bc38495439963e9aff60f3a67f322bc9b4a4a251a5ff8fb96ba47074bdfa96','Installer helper mismatch')
    spec=importlib.util.spec_from_file_location('verified_r2_installer',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def configure(m):
    m.NEW=W/'build';m.OLD=OLD;m.REL=REL;m.HASHES=HASHES;m.ARC=P/'r2-early-2pe1bf6q.cpio.gz';m.ARC_SHA=EARLY
    s=inspect.getsource(m.prepare).replace('Image-r2','Image-r3').replace('initramfs-r2.cpio.gz','initramfs-r3-early.cpio.gz')
    s=replace(s,'    out=[(n,r,f,edits.get(n,d))', '''    # Preserve the tested RTC hook, but use the matching r3 RTC module.
    rtc='bin/e850-rtc-s2mpu12.ko'
    need(hashlib.sha256(lookup[rtc]).hexdigest()=='7e5c05e7ae47cfa0cc78aafbdf3bd9a221947c0bb448634767e29545a62f4898','Old RTC module mismatch')
    rtc_src=mods['kernel/drivers/rtc/rtc-s2mpu12.ko']
    need(field(rtc_src,'name')=='rtc_s2mpu12' and field(rtc_src,'depends')=='s2mpu12_mfd' and 's2mpu12_mfd' in loaded,'RTC dependency mismatch')
    need(b'EARLY RTC RESTORED' in lookup['bin/stage1-storage'],'Missing verified early RTC hook')
    edits[rtc]=rtc_src.read_bytes()
    out=[(n,r,f,edits.get(n,d))''')
    s=replace(s,'    out.append(entries[-1]);raw=encode(out);check=', '''    for n,mode,d in [('lib/firmware',0o40755,b'')]+[(n,0o100644,d) for n,d in sorted(REGDB.items())]:
        need(n not in lookup,'Firmware archive member already present')
        out.append((n,n.encode()+b'\\0',[inode,mode,0,0,1,0,0,0,0,0,0,0,0],d));inode+=1
    out.append(entries[-1]);raw=encode(out);check=''')
    s=replace(s,"sum(n.endswith('.ko') for n in check)==42", "sum(n.endswith('.ko') for n in check)==43")
    s=replace(s,"    bb=work/'busybox';", "    need(check[rtc][1]==rtc_src.read_bytes() and all(check[n][1]==d for n,d in REGDB.items()),'RTC/firmware archive verification failed')\n    bb=work/'busybox';")
    s=s.replace('EARLY_MODULE_AND_ARCHIVE_PASS 42; original helpers and DTB retained','EARLY_MODULE_AND_ARCHIVE_PASS 43; RTC hook retained; signed regdb included')
    exec(compile(s,'r3 prepare','exec'),m.__dict__)
    m.TARGET=m.TARGET.replace('Image-r2','Image-r3').replace('initramfs-r2.cpio.gz','initramfs-r3-early.cpio.gz').replace('.e850-r2-','.e850-r3-')
    s="    for n,h in guard.items():need(sha(boot/n)==h,'Original boot file changed: '+n)"
    # Both existing guard passes use the same dictionary.
    anchor="    dest=[boot/'Image-r3'"
    m.TARGET=replace(m.TARGET,anchor,"    guard.update({'Image-r2':'338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b','initramfs-r2.cpio.gz':'6111475ca702e8909217b459c28870de87581831aaab4ba242e659b0b166cf93','initramfs-r2-early.cpio.gz':'"+EARLY+"'})\n"+s+"\n    need(Path('/sys/class/rtc/rtc0/hctosys').read_text().strip()=='1','Current RTC guard')\n"+anchor)


def verify(m):
    need(m.sha(W/'combined.diff')=='60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10','Source snapshot mismatch')
    for n,h in HASHES.items():need(m.sha(m.NEW/n)==h,'Build artifact mismatch: '+n)
    conf=(m.NEW/'.config').read_text().splitlines()
    need(all(x in conf for x in ('CONFIG_AUTOFS_FS=y','# CONFIG_USB_DUMMY_HCD is not set','CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y','CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y')),'Unexpected r3 config')
    cert=(W/'wens.der').read_bytes();need(hashlib.sha256(cert).hexdigest()=='eeb049594eb3a83e50bfb6782e7fdf9e96fbd5c2954a0bbb0931cd55321d0bcf' and cert in (m.NEW/'arch/arm64/boot/Image').read_bytes(),'Embedded certificate mismatch')
    need(subprocess.check_output(['openssl','x509','-in',str(W/'wens.pem'),'-outform','DER'])==cert,'Signer PEM mismatch')
    for n,h in FW.items():need(m.sha(W/n)==h,'Firmware mismatch: '+n)
    data=subprocess.check_output(['openssl','cms','-verify','-binary','-inform','DER','-in',str(W/'regulatory.db.p7s'),'-content',str(W/'regulatory.db'),'-certfile',str(W/'wens.pem'),'-nointern','-noverify'])
    need(data==(W/'regulatory.db').read_bytes(),'Detached signature mismatch')
    m.REGDB={'lib/firmware/'+n:(W/n).read_bytes() for n in FW}
    m.note('R3_CONFIG_AND_EMBEDDED_CERT_SIGNATURE_PASS')


def main():
    need(os.geteuid()!=0,'Run ordinary WSL user, no sudo');m=load()
    log=P/('e850-r3-install-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with log.open('x',encoding='utf-8') as m.LOG:
        try:
            m.note('LOG: '+str(log));configure(m);verify(m)
            template=P/'e850-install-bootfiles.ps1';need(m.sha(template)==m.TEMPLATE_SHA,'Transfer helper mismatch')
            work=Path(tempfile.mkdtemp(prefix='r3-candidate-',dir=B));m.note('CANDIDATE_DIR='+str(work))
            bundle,total=m.prepare(work)
            ps=m.ps_script(template.read_text(),bundle,total).replace('R2BUNDLE','R3BUNDLE').replace('R2_INSTALL_PASS:','R3_INSTALL_PASS:')
            target=ps.split("$target=@'\n",1)[1].split("\n'@",1)[0];compile(target,'target receiver','exec')
            need('Image-r3' in target and 'initramfs-r3-early.cpio.gz' in target and 'R3_INSTALL_PASS:' in ps and OLD in target and REL in target,'Transfer template mismatch')
            path=P/(work.name+'-transfer.ps1');path.write_text(ps)
            need(input('Install separate r3 files/modules only; keep r2 RTC default. Type INSTALL-R3: ')=='INSTALL-R3','Not approved')
            ok=False;failed=False
            with subprocess.Popen(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',m.call('wslpath','-w',path)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace') as proc:
                for line in proc.stdout:
                    m.note(line.rstrip());ok|='R3_INSTALL_PASS:' in line;failed|='STOP:' in line
                need(proc.wait()==0 and ok and not failed,'Install not confirmed; do not retry')
            m.note('STEP36_R3_INSTALL_PASS; no reboot/saveenv, candidate not boot tested')
        except (Exception,KeyboardInterrupt) as e:m.note('STOP: '+str(e));return 1
        finally:m.note('UPLOAD ONLY: '+str(log))
    return 0
if __name__=='__main__':sys.exit(main())

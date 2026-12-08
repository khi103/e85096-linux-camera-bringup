#!/usr/bin/env python3
"""STEP36: integrate r3 and install alongside verified r2 early boot files."""
import hashlib, importlib.util, os, re, subprocess, sys, tempfile, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
B=Path.home()/'soc-project/linux510-out-base'
W=B/'r3-regdb-6eyv3jp4'
R2='5.10.157-debian-r2-g3b6b9ca51034-dirty'
R3=R2.replace('-r2-','-r3-')
HASHES={'.config':'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777','arch/arm64/boot/Image':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1','Module.symvers':'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6','modules.order':'8eec9c696ecc384f4ca9e4347af4dd3ef439b055c57a7c2cc4656fe081e52098'}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def verified(n,h):
    p=P/n;need(hashlib.sha256(p.read_bytes()).hexdigest()==h,'Helper changed: '+n);return p

def installer():
    p=verified('e850-r2-install.py','72bc38495439963e9aff60f3a67f322bc9b4a4a251a5ff8fb96ba47074bdfa96')
    f=verified('e850-early-fix.py','fb08fb09fca27fc51f77517a643cf7799cd85f54d64a4f928a202db23014b9eb')
    spec=importlib.util.spec_from_file_location('early',f);e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
    s=p.read_text()
    anchor="    arc=work/'initramfs-r2.cpio.gz';"
    need(s.count(anchor)==1,'Archive insertion anchor mismatch')
    s=s.replace(anchor,"    raw=extend_archive(raw,work,md,recorded)\n"+anchor)
    s=s.replace('Image-r2','Image-r3').replace('initramfs-r2.cpio.gz','initramfs-r3.cpio.gz').replace('R2BUNDLE','R3BUNDLE').replace('.e850-r2-','.e850-r3-').replace('R2_INSTALL_PASS:','R3_INSTALL_PASS:').replace('EARLY_MODULE_AND_ARCHIVE_PASS 42; original helpers and DTB retained','EARLY_MODULE_AND_ARCHIVE_PASS 43; RTC and signed regdb included; DTB retained')
    m=types.ModuleType('r3_installer');exec(compile(s,str(p),'exec'),m.__dict__)
    m.NEW=W/'build';m.REL=R3;m.HASHES=HASHES
    def extend(raw,work,md,recorded):
        conf=(m.NEW/'.config').read_text().splitlines()
        need(all(x in conf for x in ('# CONFIG_USB_DUMMY_HCD is not set','CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y','CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y')),'r3 config guard')
        der=(W/'wens.der').read_bytes();need(hashlib.sha256(der).hexdigest()=='eeb049594eb3a83e50bfb6782e7fdf9e96fbd5c2954a0bbb0931cd55321d0bcf' and der in (m.NEW/'arch/arm64/boot/Image').read_bytes(),'r3 certificate absent')
        need(subprocess.check_output(['openssl','x509','-in',str(W/'wens.pem'),'-outform','DER'])==der,'PEM mismatch')
        fw={}
        for n,h in [('regulatory.db','2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b'),('regulatory.db.p7s','c941c08f51c93e46722293b85631604c3740d86c3de0c75f79aef50d2e919179')]:
            need(m.sha(W/n)==h,'Firmware hash mismatch');fw['lib/firmware/'+n]=(W/n).read_bytes()
        need(subprocess.check_output(['openssl','cms','-verify','-binary','-inform','DER','-in',str(W/'regulatory.db.p7s'),'-content',str(W/'regulatory.db'),'-certfile',str(W/'wens.pem'),'-nointern','-noverify'])==fw['lib/firmware/regulatory.db'],'Signature mismatch')
        rel='kernel/drivers/rtc/rtc-s2mpu12.ko';mod=md/rel
        need(m.sha(mod)==recorded[rel] and m.field(mod,'vermagic').split()[0]==R3 and m.field(mod,'depends')=='s2mpu12_mfd','RTC module mismatch')
        result,storage,bb=e.patch(m,raw,mod.read_bytes(),fw)
        f=work/'storage-rtc';f.write_bytes(storage);m.call('qemu-aarch64-static',work/'busybox','sh','-n',f)
        rows=m.parse(result);need(sum(n.endswith('.ko') for n,_,_,_ in rows)==43 and not any(R2 in n for n,_,_,_ in rows),'Archive inventory mismatch')
        m.note('R3_RTC_AND_REGDB_ARCHIVE_PASS');return result
    m.extend_archive=extend
    return m

def main():
    need(os.geteuid()!=0,'Run ordinary WSL user, no sudo');m=installer()
    log=P/('e850-r3-install-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with log.open('x',encoding='utf-8') as m.LOG:
        try:
            m.note('LOG: '+str(log));t=verified('e850-install-bootfiles.ps1',m.TEMPLATE_SHA)
            work=Path(tempfile.mkdtemp(prefix='r3-candidate-',dir=B));m.note('CANDIDATE_DIR='+str(work))
            bundle,total=m.prepare(work)
            m.OLD=R2
            anchor='    for n,h in guard.items():need(sha(boot/n)==h,\'Original boot file changed: \'+n)'
            need(m.TARGET.count(anchor)==2,'Target guard anchor mismatch')
            m.TARGET=m.TARGET.replace(anchor,"    guard.update({'Image-r2':'338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b','initramfs-r2-early.cpio.gz':'647a06150171801ac5368a98feafb3aee2bfe6d8f1b365cdb0938cbde4451742'})\n"+anchor)
            ps=P/(work.name+'-transfer.ps1');need(not ps.exists(),'Transfer exists');ps.write_text(m.ps_script(t.read_text(),bundle,total))
            need(input('Install separate r3 files/modules only. Type INSTALL-R3: ')=='INSTALL-R3','Not approved')
            proc=subprocess.Popen(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',m.call('wslpath','-w',ps)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
            ok=False;failed=False
            for line in proc.stdout:m.note(line.rstrip());ok|='R3_INSTALL_PASS:' in line;failed|='STOP:' in line
            need(proc.wait()==0 and ok and not failed,'Installation not confirmed')
            m.note('STEP36_R3_INSTALL_PASS; not boot tested, r2 default unchanged')
        except (Exception,KeyboardInterrupt) as ex:m.note('STOP: '+str(ex));return 1
        finally:m.note('UPLOAD ONLY: '+str(log))
    return 0
if __name__=='__main__':sys.exit(main())

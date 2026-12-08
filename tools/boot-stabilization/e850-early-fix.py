#!/usr/bin/env python3
"""Prepare/install a separate r2 early-RTC initramfs; no reboot or env writes."""
import gzip, hashlib, importlib.util, os, re, shutil, subprocess, sys, tempfile, time, zlib
from pathlib import Path
P=Path('/mnt/c/Users/Public')
B=Path.home()/'soc-project/linux510-out-base'
K=B/'cleanup-kernel-ev_rcc3q'
REL='5.10.157-debian-r2-g3b6b9ca51034-dirty'
ARC=B/'r2-candidate-n7hnhk4v/initramfs-r2.cpio.gz'
AH='6111475ca702e8909217b459c28870de87581831aaab4ba242e659b0b166cf93'
MH='7e5c05e7ae47cfa0cc78aafbdf3bd9a221947c0bb448634767e29545a62f4898'
IH='338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b'
NAME='initramfs-r2-early.cpio.gz'
LOG=None

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def note(s):
    print(s,flush=True);LOG.write(s+'\n');LOG.flush()
def read(p,h):
    d=p.read_bytes();need(sha(d)==h,'SHA mismatch: '+str(p));return d
def call(*args):return subprocess.run([str(x) for x in args],capture_output=True,check=True,timeout=60).stdout
def firmware(work,image):
    # Verify against a certificate present in the actual running Image, not merely an arbitrary signer.
    try:
        root=B/'debian-integrated-fzq_8b47/rootfs-integrated.ext4'
        db=call('debugfs','-R','cat /usr/lib/firmware/regulatory.db-upstream',root)
        sig=call('debugfs','-R','cat /usr/lib/firmware/regulatory.db.p7s-upstream',root)
        need(sha(db)=='2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b','regdb fingerprint mismatch')
        need(sha(sig)=='c941c08f51c93e46722293b85631604c3740d86c3de0c75f79aef50d2e919179','regdb signature fingerprint mismatch')
        src=B.parent/'linux510-vendor/net/wireless/certs/sforshee.hex'
        der=bytes(int(x,16) for x in re.findall(r'0x([0-9a-fA-F]{2})\b',src.read_text()))
        need(der and der in image,'Known sforshee DER not found in Image')
        cert=work/'sforshee.der';cert.write_bytes(der)
        pem=work/'sforshee.pem';pem.write_bytes(call('openssl','x509','-inform','DER','-in',cert,'-outform','PEM'))
        note(call('openssl','x509','-in',pem,'-noout','-subject','-serial').decode().strip())
        d=work/'regulatory.db';s=work/'regulatory.db.p7s';d.write_bytes(db);s.write_bytes(sig)
        # -noverify disables chain validation only; signer must be the exact embedded cert and signature must verify.
        verified=call('openssl','cms','-verify','-binary','-inform','DER','-in',s,'-content',d,'-certfile',pem,'-nointern','-noverify')
        need(verified==db,'Verified content mismatch')
        note('REGDB_SIGNATURE_PASS: embedded sforshee certificate; kernel runtime test still required')
        return {'lib/firmware/regulatory.db':db,'lib/firmware/regulatory.db.p7s':sig}
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as e:
        note('REGDB_NOT_ADDED: '+str(e));return {}

RTC_BLOCK=b'''# Restore validated PMIC RTC before starting systemd; retain boot path on RTC failure.
if [ -d /sys/bus/platform/devices/s2mpu12-rtc ] && "$BB" grep -q '^s2mpu12_mfd ' /proc/modules; then
    if "$BB" grep -q '^rtc_s2mpu12 ' /proc/modules || "$BB" insmod /bin/e850-rtc-s2mpu12.ko; then
        epoch=$("$BB" cat /sys/class/rtc/rtc0/since_epoch 2>/dev/null)
        case "$epoch" in ''|*[!0-9]*) log "EARLY RTC FAIL: unreadable time" ;;
        *) if [ "$epoch" -ge 1796705153 ] && [ "$("$BB" cat /sys/class/rtc/rtc0/hctosys 2>/dev/null)" = 1 ]; then
               log "EARLY RTC RESTORED: $epoch"
           else log "EARLY RTC FAIL: invalid time or hctosys"; fi ;;
        esac
    else log "EARLY RTC FAIL: module load"; fi
else log "EARLY RTC FAIL: PMIC child absent"; fi
'''

def patch(parser,raw,module,fw):
    rows=parser.parse(raw);old={n:(f,d) for n,_,f,d in rows};name='bin/stage1-storage';anchor=b'log "Moving mount trees to Debian root"\n'
    need(old[name][1].count(anchor)==1,'Unexpected storage helper')
    need(sum(n.endswith('.ko') for n in old)==42,'Unexpected archive module count')
    need('bin/e850-rtc-s2mpu12.ko' not in old and 'lib/firmware' not in old,'Unexpected existing entries')
    out=[(n,r,f,d.replace(anchor,RTC_BLOCK+anchor) if n==name else d) for n,r,f,d in rows[:-1]]
    inode=max(f[0] for _,_,f,_ in rows)+1
    additions=[('bin/e850-rtc-s2mpu12.ko',0o100644,module)]
    if fw:additions+=[('lib/firmware',0o40755,b'')]+[(n,0o100644,d) for n,d in sorted(fw.items())]
    for n,mode,d in additions:
        out.append((n,n.encode()+b'\0',[inode,mode,0,0,1,0,0,0,0,0,0,0,0],d));inode+=1
    result=parser.encode(out+[rows[-1]]);new={n:(f,d) for n,_,f,d in parser.parse(result)}
    need(set(new)==set(old)|{n for n,_,_ in additions},'Archive membership changed unexpectedly')
    for n in old:
        if n!=name:need(new[n]==old[n],'Original member changed: '+n)
    need(new[name][1]==old[name][1].replace(anchor,RTC_BLOCK+anchor),'RTC hook mismatch')
    for n,mode,d in additions:need(new[n][0][1]==mode and new[n][1]==d,'New member mismatch')
    return result,new[name][1],old['bin/busybox'][1]

def transport(template,arc):
    h=sha(arc.read_bytes());n=arc.stat().st_size
    items="$items=@(\n    @{Name='EARLY';Rel='"+arc.name+"';Size="+str(n)+";SHA='"+h+"'}\n)\n"
    start=template.index('$items=@(');end=template.index("$target=@'",start);template=template[:start]+items+template[end:]
    start=template.index('items=[',template.index("$target=@'"));end=template.index('\ndef need',start)
    template=template[:start]+repr([('EARLY','/boot/'+NAME,n,h)]).join(['items=',''])+template[end:]
    anchor="    directory('/EFI');directory('/EFI/firmware')"
    need(template.count(anchor)==1,'Target template mismatch')
    template=template.replace(anchor,"    need(os.uname().release=="+repr(REL)+",'Wrong running kernel')\n    need(sha('/boot/Image-r2')=="+repr(IH)+" and sha('/boot/initramfs-r2.cpio.gz')=="+repr(AH)+",'Current r2 files changed')\n    need(os.path.exists('/sys/class/rtc/rtc0/since_epoch') and int(open('/sys/class/rtc/rtc0/since_epoch').read())>=1796705153,'RTC not running')")
    template=template.replace("    fsync_dir('/EFI');fsync_dir('/');say('COMPLETE')","    fsync_dir('/boot');say('COMPLETE')")
    template=re.sub(r'(?m)^    \$root=.*\n    if\(-not\(Test-Path -LiteralPath \$root\)\).*\n','    $root=$env:PUBLIC\n',template,count=1)
    template=re.sub(r'(?m)^    if\(\(Read-Host .*\n','',template,count=1)
    need('$root=$env:PUBLIC' in template and 'Read-Host' not in template,'Transfer template substitution failed')
    target=template.split("$target=@'\n",1)[1].split("\n'@",1)[0];compile(target,'target receiver','exec')
    return template

def main():
    global LOG
    need(os.geteuid()!=0,'Run as ordinary WSL user, no sudo')
    log=P/('e850-early-fix-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with log.open('x',encoding='utf-8') as LOG:
        try:
            note('LOG: '+str(log));helper=P/'e850-r2-install.py'
            read(helper,'72bc38495439963e9aff60f3a67f322bc9b4a4a251a5ff8fb96ba47074bdfa96')
            spec=importlib.util.spec_from_file_location('parser',helper);parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
            template=read(P/'e850-install-bootfiles.ps1','ee48a69510e4c9545c68a62213fa70f182898c9aab3a3dcda98222b021bde26f').decode()
            image=read(K/'arch/arm64/boot/Image',IH);arc=read(ARC,AH)
            mod=K/'module-root/lib/modules'/REL/'kernel/drivers/rtc/rtc-s2mpu12.ko';module=read(mod,MH)
            need(call('modinfo','-F','vermagic',mod).decode().split()[0]==REL and call('modinfo','-F','depends',mod).decode().strip()=='s2mpu12_mfd','RTC dependency or release mismatch')
            work=Path(tempfile.mkdtemp(prefix='r2-early-',dir=B));note('CANDIDATE_DIR='+str(work));fw=firmware(work,image)
            raw,storage,bb=patch(parser,gzip.decompress(arc),module,fw)
            (work/'storage').write_bytes(storage);(work/'busybox').write_bytes(bb);(work/'busybox').chmod(0o755)
            call('qemu-aarch64-static',work/'busybox','sh','-n',work/'storage')
            packed=gzip.compress(raw,compresslevel=9,mtime=0);need(len(packed)<=0x300000,'Archive exceeds RAM buffer')
            f=P/(work.name+'.cpio.gz');need(not f.exists(),'Host output exists');f.write_bytes(packed)
            note(f'EARLY_CANDIDATE_READY {NAME} bytes={len(packed)} CRC32={zlib.crc32(packed):08x} SHA256={sha(packed)} REGDB={bool(fw)}')
            ps=P/(work.name+'-transfer.ps1');ps.write_text(transport(template,f))
            need(input('Install new early initramfs only; old r2 default unchanged. Type INSTALL-EARLY: ')=='INSTALL-EARLY','Not approved')
            p=subprocess.Popen(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',call('wslpath','-w',ps).decode().strip()],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
            ok=False;failed=False
            for line in p.stdout:
                note(line.rstrip());ok|=('EARLY INSTALL_PASS '+sha(packed) in line or 'EARLY ALREADY_PRESENT '+sha(packed) in line);failed|='STOP:' in line
            need(p.wait()==0 and ok and not failed,'Transfer not confirmed')
            note('STEP32_EARLY_INSTALL_PASS; no reboot, no env change, not boot tested')
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e));return 1
        finally:note('UPLOAD ONLY: '+str(log))
    return 0
if __name__=='__main__':sys.exit(main())

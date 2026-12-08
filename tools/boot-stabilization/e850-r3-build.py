#!/usr/bin/env python3
"""STEP35: isolated host build with upstream regdb key and no dummy UDC."""
import hashlib, os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
P=Path('/mnt/c/Users/Public'); B=Path.home()/'soc-project/linux510-out-base'
S=B.parent/'linux510-vendor'; K=B/'cleanup-kernel-ev_rcc3q'
BASE='3b6b9ca5103485746684be1921bc01c0c04c8420'
CERT='3c2a8ebe3fe66a5f77d4c164a0bea8e2ff37b455'
CERT_BLOB='0d50369bede98989aaa585f98008a6e9f690494e'
LOG=None

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(d):return hashlib.sha256(d).hexdigest()
def digest(p):return sha(p.read_bytes())
def note(s):print(s,flush=True);LOG.write(s+'\n');LOG.flush()
def run(*args,timeout=120):
    p=subprocess.run([str(x) for x in args],capture_output=True,timeout=timeout)
    if p.returncode:raise RuntimeError(str(args[0])+' rc='+str(p.returncode)+' '+p.stderr.decode(errors='replace')[-4000:])
    return p.stdout

def recipe(template):
    edits={
        'SRC="$HOME/soc-project/linux510-vendor"':'SRC="$NEW/../vendor-src"',
        'OLD="$BASE/systemd-kernel-RgINyh"':'OLD="$BASE/cleanup-kernel-ev_rcc3q"',
        'SNAP="$BASE/boot-integration-inputs-jrq56oss/local-source/vendor-tree.diff"':'SNAP="$NEW/../combined.diff"',
        'kmake() { make -C "$SRC" O="$NEW"':'kmake() { make -C "$SRC" O="$NEW"',
        "-e AUTOFS_FS --set-str LOCALVERSION '-debian-r2'":"-d USB_DUMMY_HCD --set-str LOCALVERSION '-debian-r3'",
        'CONFIG_LOCALVERSION="-debian-r2"':'CONFIG_LOCALVERSION="-debian-r3"',
        "{'CONFIG_AUTOFS_FS','CONFIG_LOCALVERSION'}":"{'CONFIG_USB_DUMMY_HCD','CONFIG_LOCALVERSION'}",
        '5.10.157-debian-r2-g3b6b9ca51034-dirty':'5.10.157-debian-r3-g3b6b9ca51034-dirty',
        '"$BASE/ext-$m"':'"$OLD/ext-$m"',
        'AUTOFS_CANDIDATE_HOST_PASS':'R3_CANDIDATE_HOST_PASS',
    }
    s=template.split("BUILD=r'''",1)[1].split("'''",1)[0]
    for old,new in edits.items():
        need(s.count(old)==1,'Build template mismatch: '+old);s=s.replace(old,new)
    s=s.replace('grep -qx \'CONFIG_AUTOFS_FS=y\' "$NEW/.config"','''grep -qx 'CONFIG_AUTOFS_FS=y' "$NEW/.config"
grep -qx '# CONFIG_USB_DUMMY_HCD is not set' "$NEW/.config"
grep -qx 'CONFIG_CFG80211_REQUIRE_SIGNED_REGDB=y' "$NEW/.config"
grep -qx 'CONFIG_CFG80211_USE_KERNEL_REGDB_KEYS=y' "$NEW/.config"''')
    return s

def main():
    global LOG
    need(os.geteuid()!=0,'Run ordinary WSL user, no sudo')
    lp=P/('e850-r3-build-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with lp.open('x',encoding='utf-8') as LOG:
        try:
            note('LOG: '+str(lp))
            hashes={'.config':'74c0572ed8ea2441f40ab51af623c1b212bd9372181c536c548bf7dbcbc5df17','arch/arm64/boot/Image':'338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b','source.diff':'ae6a30c05fa7a73c0c64b96612e6d9b870c244985457ff5dd4b896d785a1006e'}
            for n,h in hashes.items():need(digest(K/n)==h,'r2 artifact changed: '+n)
            need(run('git','-C',S,'rev-parse','HEAD').decode().strip()==BASE,'Vendor HEAD changed')
            def diff(s):return run('git','-C',s,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')
            snap=(K/'source.diff').read_bytes();need(diff(S)==snap,'Vendor source changed')
            need(not run('git','-C',S,'ls-files','--others','--exclude-standard').strip(),'Unexpected untracked sources')
            need(os.statvfs(B).f_bavail*os.statvfs(B).f_frsize>=24*1024**3,'Need 24 GiB available for isolated source/build')
            old=P/'e850-kernel-cleanup.py';need(digest(old)=='71b315ea7a31e8d3885171dad181ef4d8397e7a2f0db11fc9c7ca07f2e4a8c32','Builder identity mismatch')
            build=recipe(old.read_text());run('bash','-n', '-c',build)
            w=Path(tempfile.mkdtemp(prefix='r3-regdb-',dir=B));note('CANDIDATE_DIR='+str(w))
            url='https://raw.githubusercontent.com/torvalds/linux/'+CERT+'/net/wireless/certs/wens.hex'
            with urllib.request.urlopen(url,timeout=30) as r:cert=r.read(65537)
            need(len(cert)<65537 and hashlib.sha1(b'blob '+str(len(cert)).encode()+b'\0'+cert).hexdigest()==CERT_BLOB,'Official certificate blob mismatch')
            der=bytes(int(x,16) for x in re.findall(rb'0x([0-9a-fA-F]{2})\b',cert));(w/'wens.der').write_bytes(der);(w/'wens.hex').write_bytes(cert)
            pem=w/'wens.pem';pem.write_bytes(run('openssl','x509','-inform','DER','-in',w/'wens.der','-outform','PEM'))
            note(run('openssl','x509','-in',pem,'-noout','-subject','-serial','-fingerprint','-sha256').decode().strip())
            d=B/'r2-early-2pe1bf6q'
            for n,h in [('regulatory.db','2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b'),('regulatory.db.p7s','c941c08f51c93e46722293b85631604c3740d86c3de0c75f79aef50d2e919179')]:
                data=(d/n).read_bytes();need(sha(data)==h,'Firmware changed: '+n);(w/n).write_bytes(data)
            need(run('openssl','cms','-verify','-binary','-inform','DER','-in',w/'regulatory.db.p7s','-content',w/'regulatory.db','-certfile',pem,'-nointern','-noverify')==(w/'regulatory.db').read_bytes(),'Signature/content mismatch')
            note('REGDB_SIGNER_AND_SIGNATURE_PASS; exact upstream key; kernel verification remains enabled')
            need(input('Build separate r3 kernel and matching modules on WSL only. Type BUILD-R3: ')=='BUILD-R3','Not approved')
            src=w/'vendor-src';out=w/'build';out.mkdir();run('git','-C',S,'worktree','add','--detach',src,BASE,timeout=600)
            run('git','-C',src,'apply','--check',K/'source.diff');run('git','-C',src,'apply',K/'source.diff');need(diff(src)==snap,'Reconstructed source mismatch')
            cp=src/'net/wireless/certs/wens.hex';need(not cp.exists(),'wens certificate already exists');cp.write_bytes(cert);run('git','-C',src,'add','-N','net/wireless/certs/wens.hex')
            (w/'combined.diff').write_bytes(diff(src));note('R3_SOURCE_DIFF_SHA256='+digest(w/'combined.diff'))
            bp=out/'build-r3.sh';bp.write_text(build);note('BUILD_DIR='+str(out))
            with (out/'build.log').open('w') as f:rc=subprocess.run(['bash',str(bp),str(out)],stdout=f,stderr=subprocess.STDOUT).returncode
            lines=(out/'build.log').read_text(errors='replace').splitlines();note('\n'.join(lines[-35:]));need(rc==0 and 'R3_CANDIDATE_HOST_PASS' in lines,'Host build failed; full log retained')
            need(der in (out/'arch/arm64/boot/Image').read_bytes(),'New certificate missing from Image')
            for n,h in hashes.items():need(digest(K/n)==h,'Original r2 artifact changed: '+n)
            need(diff(S)==snap,'Original source changed')
            note((out/'config.diff').read_text());note((out/'SHA256SUMS').read_text());note((out/'kernel.release').read_text());note('STEP35_R3_HOST_PASS; no board changes or reboot')
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e));return 1
        finally:note('UPLOAD ONLY: '+str(lp))
    return 0
if __name__=='__main__':sys.exit(main())

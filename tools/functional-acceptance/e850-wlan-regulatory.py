#!/usr/bin/env python3
"""Read-only WLAN regulatory parser/firmware closure and network-tool readiness."""
import hashlib, json, os, re, subprocess, sys, tarfile, time, types, zipfile
from pathlib import Path

P=Path('/mnt/c/Users/Public')
HOME=Path.home()/'soc-project'
PREV='e850-wlan-stop-evidence.py'
PREV_SHA='8593f3c2faf5b080387a4c0356f2dcd6b82622ef3921a0084c59c9326a0a4759'
PASS='e850-wlan-firmware-resume-20261214-152148-a85a15.zip'
PASS_SHA='649bc99ce16290dc2ca26f1467ae7c51a77dabc69811514866f0ce0bfcf34306'
BOOT='79725f8c-3ce3-4883-a7a1-7c0565979e36'
FW_SHA='775450bb074237ac2577fee11a8a8143258d465a0b5ca5617e79ba273df56c7c'
REG='vendor/etc/wifi/slsi_reg_database.bin'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,cap):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p))
    b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b
def save(p,v):
    p.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n',encoding='utf-8')
def prior():
    checked(P/PASS,PASS_SHA,300000)
    with zipfile.ZipFile(P/PASS) as z:
        need(z.testzip() is None,'Prior ZIP CRC')
        r=json.loads(z.read('wifi/network-result.json'))
        need(r['boot']==BOOT and r['scan_data']=='PASS' and r['bss_count']==46 and r['scan_rc']==0,'Prior scan evidence differs')
        k=z.read('wifi/kernel.kmsg')
        need(len(k)==196220 and sha(k)=='7f2a869efc450f07918bf4ae7676687134894424d1c5d99d1fe2b26028615b46' and b'Failed to read regdb freq_ranges' in k,'Prior regulatory evidence differs')
def host(out):
    p=HOME/'linux510-out-base/r3-wlbt-firmware-3zdk8gm5/wlbt-firmware-host-only.tar.gz'
    checked(p,FW_SHA,2000000)
    with tarfile.open(p,'r:gz') as t:
        members=t.getmembers();need(1<len(members)<=513 and len({m.name for m in members})==len(members),'Package inventory')
        need(all(m.isfile() and 0<m.size<=16*1024*1024 for m in members) and sum(m.size for m in members)<=64*1024*1024,'Package bounds')
        files={m.name:t.extractfile(m).read() for m in members}
    m=json.loads(files.pop('manifest.json'))
    need(m['files']=={n:[len(v),sha(v)] for n,v in files.items()} and REG in files,'Package manifest or regdb missing')
    data=files[REG];need(0<len(data)<=2*1024*1024,'Regdb extent')
    (out/'slsi_reg_database.bin').write_bytes(data)
    save(out/'firmware-identity.json',{'package_sha256':FW_SHA,'regdb':[len(data),sha(data)],'files':m['files']})
    root=HOME/'linux510-vendor'
    scope=[root/'drivers/net/wireless/scsc',root/'drivers/misc/samsung/scsc']
    matches=[];total=0
    needles=(b'slsi_read_regulatory',b'slsi_reg_database.bin',b'firmware_read(',b'struct slsi_reg')
    for folder in scope:
        need(folder.is_dir(),'Missing source directory '+str(folder))
        for p in sorted(folder.rglob('*')):
            if p.suffix not in ('.c','.h') or not p.is_file() or p.is_symlink():continue
            need(p.stat().st_size<=4*1024*1024,'Unexpected source size '+str(p))
            b=p.read_bytes()
            if not any(n in b for n in needles):continue
            total+=len(b);need(total<=8*1024*1024,'Source selection bound')
            rel=p.relative_to(root).as_posix();dest=out/'source'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
            matches.append({'path':rel,'size':len(b),'sha256':sha(b)})
    need(any('drivers/net/wireless/scsc/' in m['path'] for m in matches),'Regulatory parser source not found')
    rels=[m['path'] for m in matches]
    def git(args):
        r=subprocess.run(['git','-C',str(root)]+args,capture_output=True,text=True,timeout=20)
        need(r.returncode==0,'Source provenance git '+args[0]);return r.stdout
    save(out/'source-identity.json',{'head':git(['rev-parse','HEAD']).strip(),'status':git(['status','--porcelain','--']+rels),'members':matches,'scope':'current local source; compiled module source identity not independently established'})
    return (len(data),sha(data))
def live(q,out,expected):
    def query(name,cmd):
        text=q(cmd,45);(out/name).write_text(text,encoding='utf-8');return text.splitlines()
    need(BOOT in query('boot.txt','cat /proc/sys/kernel/random/boot_id'),'Boot changed')
    rows=query('regdb-live.txt','test -f /'+REG+' && stat -c %s /'+REG+' && sha256sum /'+REG)
    need(str(expected[0]) in rows and any(re.fullmatch(expected[1]+r'\s+/'+re.escape(REG),x) for x in rows),'Live regdb differs from verified package')
    query('regulatory.txt','iw reg get')
    query('channels.txt',"iw phy phy0 info | grep -E 'MHz|disabled|no IR|radar detection' || true")
    query('network-tools.txt','for n in wpa_supplicant wpa_cli networkctl dhclient udhcpc ssh sshd ping; do printf "%s " "$n"; command -v "$n" || echo ABSENT; done; for n in systemd-networkd wpa_supplicant wpa_supplicant@wlan0 ssh; do printf "%s " "$n"; systemctl is-active "$n" || true; done')
    query('link.txt','iw dev wlan0 link; ip -4 -o addr show dev wlan0; ip -4 route show dev wlan0')
    need(BOOT in query('final-boot.txt','cat /proc/sys/kernel/random/boot_id'),'Boot changed during query')
def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run')
    out=P/('e850-wlan-regulatory-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();rc=0
    with (out/'session.log').open('xb') as log:
        try:
            prior()
            expected=host(out)
            p=P/PREV;data=checked(p,PREV_SHA,65536);m=types.ModuleType('readback');m.__file__=str(p);exec(compile(data,str(p),'exec'),m.__dict__)
            m.collect=lambda q,d:live(q,d,expected)
            m.session(out,log)
            print('WLAN_REGULATORY_EVIDENCE_COMPLETE; no RF action or state change',flush=True)
        except (Exception,KeyboardInterrupt) as ex:
            msg='STOP: '+str(ex)+'; preserve ACM; no retry/reset';print(msg,flush=True);log.write((msg+'\n').encode());rc=1
    dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file() and not p.is_symlink():z.write(p,p.relative_to(out).as_posix())
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD: '+str(dst),flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

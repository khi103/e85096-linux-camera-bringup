#!/usr/bin/env python3
"""Recover only vendor Wi-Fi firmware from the retained student eMMC backup.
Host-only; no device, mount, firmware loading, source modification or installation.
LP layout: AOSP liblp metadata_format.h; reference workflow: pinned professor
wifi-fw-extract.sh/lpunpack-min.py. Do not assume reference extent offsets.
"""
import binascii, hashlib, json, os, re, shutil, stat, struct, subprocess, sys, tarfile, tempfile, time, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OUT=Path.home()/'soc-project/linux510-out-base'
BACKUP=Path('/mnt/d/soc-project/backups/EXP093-emmc-user-20261204-120437-6b39122f/mmcblk0.img.partial')
BACKUP_SIZE=2641362944
GPT_HASH='0537d791c15dd381a9deb8ebc5889bdd42ad437154283b0ca3c250d80f53cdc0'
SUPER=(258960,7631759)
DISK_SECTORS=122142720
EVID='e850-r3-integration-20261209-134150-bf2663.zip'
EVID_SHA='104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9'
LOG='e850-stabilized-trial-20261212-151531-yl7p0y5k.log'
LOG_SHA='3c10b8ceb331d2c042f7cf0ae0a74835353f6f59f32405c65cdd25cc2aede158'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
CAP=64*1024*1024
SECTOR=512


def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def crc(b):return binascii.crc32(b)&0xffffffff
def checked(p,h,limit):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Missing/unsafe input '+str(p))
    b=p.read_bytes();need(sha(b)==h,'Input hash mismatch '+str(p));return b

def read_at(f,off,n,limit):
    need(0<=off<=limit and 0<=n<=limit-off,'Requested extent not present in backup')
    f.seek(off);b=f.read(n);need(len(b)==n,'Unexpected EOF');return b

def gpt(f,limit,expected_hash=GPT_HASH,expected_extent=SUPER,sectors=DISK_SECTORS):
    h=read_at(f,SECTOR,SECTOR,limit)
    magic,ver,hs,want,res,cur,alt,first,last,guid,entry,num,size,ec=struct.unpack_from('<8sIIIIQQQQ16sQIII',h)
    need(magic==b'EFI PART' and ver==0x10000 and 92<=hs<=512 and res==0 and cur==1 and alt==sectors-1,'Unexpected primary GPT identity')
    need(crc(h[:16]+b'\0'*4+h[20:hs])==want,'Primary GPT header CRC')
    need(entry==2 and num==24 and size==128 and first<=last<sectors-1,'Unexpected GPT entry geometry')
    b=read_at(f,entry*SECTOR,num*size,limit)
    need(crc(b)==ec and sha(b)==expected_hash,'Primary GPT array CRC/identity mismatch')
    found=[]
    for i in range(num):
        v=b[i*size:(i+1)*size];name=v[56:128].decode('utf-16le').split('\0')[0]
        if name=='super':found.append((i+1,*struct.unpack_from('<QQ',v,32)))
    need(found==[(12,*expected_extent)] and first<=expected_extent[0]<=expected_extent[1]<=last,'Unexpected super partition')
    return expected_extent[0]*SECTOR,(expected_extent[1]-expected_extent[0]+1)*SECTOR

def geometry(b):
    need(len(b)==52,'Short LP geometry')
    magic,size,checksum,maximum,slots,block=struct.unpack('<II32sIII',b)
    need(magic==0x616c4467 and size==52 and hashlib.sha256(b[:8]+b'\0'*32+b[40:]).digest()==checksum,'LP geometry checksum/magic')
    need(512<=maximum<=1024*1024 and maximum%512==0 and 1<=slots<=4 and block in (512,1024,2048,4096,8192,16384),'Unsupported LP geometry')
    return maximum,slots,block

def name36(b):
    n=b.split(b'\0',1)[0].decode('ascii');need(re.fullmatch(r'[A-Za-z0-9_.-]{1,36}',n) is not None,'Invalid LP name');return n

def lp_header(f,offset,maximum,limit,super_size,min_sector):
    head=read_at(f,offset,128,limit)
    magic,major,minor,hs=struct.unpack_from('<IHHI',head)
    need(magic==0x414c5030 and major==10 and minor in (0,1,2) and hs==(256 if minor==2 else 128),'Unsupported LP metadata version')
    h=read_at(f,offset,hs,limit)
    need(hashlib.sha256(h[:12]+b'\0'*32+h[44:]).digest()==h[12:44],'LP header checksum')
    ts=struct.unpack_from('<I',h,44)[0];need(0<ts<=maximum-hs,'LP table size')
    t=read_at(f,offset+hs,ts,limit);need(hashlib.sha256(t).digest()==h[48:80],'LP table checksum')
    desc=[struct.unpack_from('<III',h,80+12*i) for i in range(4)]
    tables=[];interval=[]
    for (off,count,width),want in zip(desc,(52,24,48,64)):
        need(width==want and 0<count<=4096 and off+count*width<=len(t),'LP table descriptor')
        interval.append((off,off+count*width));tables.append([t[off+i*width:off+(i+1)*width] for i in range(count)])
    q=sorted(interval);need(q[0][0]==0 and q[-1][1]==len(t) and all(a[1]==b[0] for a,b in zip(q,q[1:])),'LP table overlap/gap')
    parts,ext,groups,dev=tables
    need(len(dev)==1,'Multi-device super unsupported')
    first,align,align_off,devsize=struct.unpack_from('<QIIQ',dev[0]);flags=struct.unpack_from('<I',dev[0],60)[0]
    need(name36(dev[0][24:60])=='super' and flags==0 and min_sector<=first<devsize//512 and 0<devsize<=super_size and devsize%512==0,'LP backing device identity/range')
    entries=[];names=set();used=[]
    for p in parts:
        name=name36(p[:36]);attr,fi,ne,group=struct.unpack_from('<IIII',p,36)
        need(name not in names and fi+ne<=len(ext) and group<len(groups),'LP partition entries');names.add(name)
        ranges=[]
        for raw in ext[fi:fi+ne]:
            count,typ,start,d=struct.unpack('<QIQI',raw)
            need(count>0,'LP zero-length extent')
            if typ==0:
                need(d==0 and first<=start and start+count<=devsize//512,'LP linear extent outside device')
                used.append((start,start+count));ranges.append((start*512,count*512))
            else:
                need(typ==1 and name!='vendor','Unsupported vendor extent type');ranges.append(None)
        if name=='vendor':entries.append(ranges)
    q=sorted(used);need(all(a[1]<=b[0] for a,b in zip(q,q[1:])),'LP overlapping extents')
    need(len(entries)==1 and 1<=len(entries[0])<=64 and all(v is not None for v in entries[0]),'Missing exact linear vendor partition')
    return entries[0],sha(h+t)

def vendor_ranges(f,base,span,limit):
    a=read_at(f,base+4096,52,limit);b=read_at(f,base+8192,52,limit)
    maximum,slots,_=geometry(a);need(a==b,'Primary/backup LP geometry differs');geometry(b)
    metadata_end=12288+2*maximum*slots
    need(metadata_end<=span,'LP metadata outside super')
    r,h=lp_header(f,base+12288,maximum,limit,span,(metadata_end+511)//512)
    s,k=lp_header(f,base+12288+maximum*slots,maximum,limit,span,(metadata_end+511)//512)
    need(r==s and h==k,'Primary/backup slot0 metadata differs')
    size=sum(n for _,n in r);need(0<size<=2*1024**3,'Vendor size outside supported bound')
    need(all(off+n<=span and base+off+n<=limit for off,n in r),'Vendor extent extends beyond captured prefix; no extraction')
    return [(base+off,n) for off,n in r],h

def copy_vendor(f,ranges,limit,dst):
    h=hashlib.sha256();total=0
    with dst.open('xb') as o:
        for off,size in ranges:
            while size:
                n=min(size,4*1024*1024);b=read_at(f,off,n,limit);o.write(b);h.update(b);off+=n;size-=n;total+=n
        o.flush();os.fsync(o.fileno())
    need(dst.stat().st_size==total and digest(dst)==h.hexdigest(),'Copied vendor image hash differs')
    return total,h.hexdigest()

def run_ro(args,cwd,log,timeout):
    with log.open('xb') as f:
        r=subprocess.run(args,cwd=cwd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    need(r.returncode==0,'Read-only tool RC='+str(r.returncode)+' '+str(log))

def firmware_files(root):
    need(root.is_dir() and not root.is_symlink(),'Vendor /etc/wifi missing')
    files={};total=0;count=0
    for d,dirs,ns in os.walk(root,followlinks=False):
        dirs.sort();ns.sort()
        for n in dirs+ns:
            p=Path(d)/n;rel=p.relative_to(root).as_posix()
            need(not p.is_symlink() and p.resolve()==root.resolve()/rel and all(re.fullmatch(r'[A-Za-z0-9_.+-]+',k) and k not in ('.','..') for k in Path(rel).parts),'Unsafe vendor file '+rel)
            if p.is_dir():continue
            count+=1;need(p.is_file() and count<=512 and p.stat().st_size<=16*1024*1024,'Unsupported firmware file '+rel)
            total+=p.stat().st_size;need(total<=CAP,'Firmware directory size limit')
            # Copy only firmware/HCF/regulatory binary payloads; no identity or credential files.
            if not re.fullmatch(r'(?:mx140(?:_s61[12])?\.bin|mx140(?:_s61[12])?_[A-Za-z0-9_.+-]+\.hcf|slsi_reg_database\.bin|mx140(?:_s61[12])?/(?:conf|debug)/[A-Za-z0-9_./+-]+\.(?:hcf|bin))',rel):continue
            raw=p.read_bytes();need(len(raw)==p.stat().st_size and raw,'Empty/changed firmware file '+rel);files[rel]=raw
    # Generic name is a candidate, not proof of the RF version. Preserve source names, no renaming.
    bins=[n for n in ('mx140.bin','mx140_s612.bin') if n in files]
    need(bins and all(128*1024<=len(files[n])<=16*1024*1024 for n in bins),'No plausible generic/S612 firmware binary')
    hcf=[n for n in files if n.endswith('.hcf')];need(hcf,'No HCF configuration found')
    for n in bins:
        stem=n[:-4];need(any(x in files for x in (stem+'_wlan.hcf',stem+'/conf/wlan/wlan.hcf',stem+'/conf/nacho_s620_erd/wlan/wlan.hcf')),'Missing expected WLAN HCF for '+n)
    return files,bins,hcf

def driver_context():
    raw=checked(P/EVID,EVID_SHA,4*1024*1024)
    import io
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'STEP48 evidence CRC');cfg=z.read('build/config.txt').decode();g=json.loads(z.read('module-graph.json'))
    for line in ('CONFIG_SCSC_CORE=m','CONFIG_SCSC_PLATFORM=m','CONFIG_SCSC_WLAN=m','CONFIG_SCSC_BT=m','CONFIG_SCSC_WLBT_CONFIG_PLATFORM="nacho_s620_erd"','# CONFIG_SCSC_BT_BLUEZ is not set'):
        need(line in cfg.splitlines(),'Archived WLBT config differs '+line)
    for n in ('scsc_mx','scsc_platform_mif','scsc_wlan','scsc_bt'):need(n in g['modules'],'WLBT module graph missing '+n)
    return {'wlan':'module built; firmware runtime not tested','bt':'module built; CONFIG_SCSC_BT_BLUEZ not set; review Debian HCI path before activation','hcf_platform':'nacho_s620_erd','firmware_request':'../etc/wifi/mx140*.bin (source review)','runtime':'NOT_RUN'}

def package(dst,files,mf):
    import io
    members={'vendor/etc/wifi/'+n:b for n,b in files.items()};mf=dict(mf,files={n:[len(b),sha(b)] for n,b in members.items()});members['manifest.json']=(json.dumps(mf,sort_keys=True,indent=2)+'\n').encode()
    with tarfile.open(dst,'x:gz',format=tarfile.USTAR_FORMAT) as t:
        for n,b in members.items():i=tarfile.TarInfo(n);i.size=len(b);i.mode=0o600;t.addfile(i,io.BytesIO(b))
    with tarfile.open(dst,'r:gz') as t:
        need(len(t.getmembers())==len(members) and set(t.getnames())==set(members) and all(t.extractfile(n).read()==b for n,b in members.items()),'Firmware tar roundtrip')
    return mf

def main():
    if len(sys.argv)!=1:raise SystemExit('Run without arguments in ordinary WSL')
    need(os.geteuid()!=0,'Do not run as root')
    fd,logpath=tempfile.mkstemp(prefix='e850-wlbt-firmware-'+time.strftime('%Y%m%d-%H%M%S')+'-',suffix='.log',dir=P)
    with os.fdopen(fd,'w',encoding='utf-8',buffering=1) as log:
        def note(s):print(s,flush=True);print(s,file=log,flush=True)
        try:
            prior=checked(P/LOG,LOG_SHA,8192).decode();need('STABILIZED_BOTH_TRIAL_PROFILES_READY_NOT_FOR_INSTALL' in prior and 'HOST_ONLY_COMPLETE' in prior,'Prior host checkpoint differs')
            ctx=driver_context();note('WLBT_DRIVER_CONFIG '+json.dumps(ctx,sort_keys=True))
            need(BACKUP.is_file() and not BACKUP.is_symlink(),'Retained original partial backup absent; no board access attempted')
            need(shutil.disk_usage(OUT).free>=3*1024**3,'Need at least 3 GiB free for local copy')
            work=Path(tempfile.mkdtemp(prefix='r3-wlbt-firmware-',dir=OUT));note('WORK '+str(work))
            with BACKUP.open('rb') as f:
                before=os.fstat(f.fileno());need(stat.S_ISREG(before.st_mode) and before.st_size==BACKUP_SIZE,'Original partial backup type/size differs')
                base,span=gpt(f,before.st_size);ranges,mhash=vendor_ranges(f,base,span,before.st_size)
                note('GPT_LP_VENDOR_EXTENTS_WITHIN_CAPTURED_PREFIX_PASS '+json.dumps(ranges));note('LP_METADATA_SHA256 '+mhash)
                vendor=work/'vendor.img';size,h=copy_vendor(f,ranges,before.st_size,vendor)
                after=os.fstat(f.fileno());need((before.st_size,before.st_mtime_ns,before.st_ino)==(after.st_size,after.st_mtime_ns,after.st_ino),'Backup changed during read')
            note('VENDOR_COPY_SHA256 '+str(size)+' '+h)
            with vendor.open('rb') as f:need(read_at(f,1080,2,size)==b'\x53\xef','Vendor copy is not ext filesystem')
            tools={k:shutil.which(k) or ('/usr/sbin/'+k if Path('/usr/sbin/'+k).is_file() else None) for k in ('e2fsck','debugfs')};need(all(tools.values()),'Missing e2fsprogs tools (no automatic installation)')
            run_ro([tools['e2fsck'],'-f','-n',str(vendor)],work,work/'e2fsck.log',300)
            dest=work/'extracted';dest.mkdir();run_ro([tools['debugfs'],'-R','rdump /etc/wifi extracted',str(vendor)],work,work/'debugfs.log',300)
            need(digest(vendor)==h,'Read-only vendor copy unexpectedly changed')
            files,bins,hcf=firmware_files(dest/'wifi');note('FIRMWARE_NAMES '+json.dumps(bins));note('HCF_COUNT '+str(len(hcf)));note('REGDB_PRESENT '+str('slsi_reg_database.bin' in files))
            for n in bins:
                # Only emit a narrowly scoped firmware-family marker, never arbitrary raw strings.
                markers=sorted(set(m.decode() for m in re.findall(rb'S61[12]_E3830_[A-Za-z0-9_]{1,40}',files[n])));note('FIRMWARE_FAMILY_MARKERS '+n+' '+repr(markers[:10]))
            mf=package(work/'wlbt-firmware-host-only.tar.gz',files,{'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','source':'retained student partial eMMC copy; completeness of full disk NOT established','vendor_sha256':h,'lp_metadata_sha256':mhash,'context':ctx,'firmware_names':bins,'hcf_count':len(hcf),'regdb_present':'slsi_reg_database.bin' in files})
            note('WLBT_FIRMWARE_HOST_CANDIDATE_READY_NOT_FOR_INSTALL '+str(work/'wlbt-firmware-host-only.tar.gz')+' SHA256='+digest(work/'wlbt-firmware-host-only.tar.gz'));note('HOST_ONLY_COMPLETE; RF/firmware ABI and Debian Bluetooth HCI/runtime unverified');rc=0
        except Exception as e:note('STOP: '+str(e));rc=1
        note('RESULT '+logpath);return rc
if __name__=='__main__':sys.exit(main())

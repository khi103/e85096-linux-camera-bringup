#!/usr/bin/env python3
"""Host-only: isolate unconfigured camera ports, prepare exact poll fix and close remaining source gaps.
No build, installation, board access, clock/voltage/IRQ/firmware changes, or log suppression.
All generated candidates are NOT FOR INSTALL/BOOT. Private result ZIP only.
"""
import binascii, difflib, hashlib, io, json, os, re, struct, subprocess, sys, tarfile, tempfile, time, zipfile
from pathlib import Path, PurePosixPath
P=Path('/mnt/c/Users/Public'); OUT=Path.home()/'soc-project/linux510-out-base'
BASE=OUT/'r3-regdb-6eyv3jp4'; SRC=BASE/'vendor-src'; OV=OUT/'r3-camera-lifecycle-g9dbmzzy/vendor-src'; DVS=OUT/'r3-dvs-compatible-oneahpgc/vendor-src'
HEAD='3b6b9ca5103485746684be1921bc01c0c04c8420'; DELTA='60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'
CAM='drivers/media/platform/exynos/camera/'
CAP=160*1024*1024; SOURCE_CAP=24*1024*1024; RESULT_CAP=32*1024*1024; PER_FILE=2*1024*1024
AUTO='e850-autonomous-platform-20261212-013816-9abafe.tar.gz'; AUTO_SHA='3df1ce9fa7f96d0acb9d03928bda2a68b5dbdf2749acd4eebef49e479e6bb221'
DVS_PKG='e850-dvs-profile-20261212-033608-2gbvsph9.tar.gz'; DVS_SHA='9d0d410990512dd0034bb1d3a27d7bfa4ab8222645dabcb8162e6a9b26396a04'
DTS='arch/arm64/boot/dts/exynos/board/erd/camera/s5e3830-erd3830-camera.dtsi'
DTS_SHA='badc323c05cb8366bb36a3f218e3196a90bf6ad1132619244001ea655880415b'
DTBS={'ov5647':('boot-kit/ov5647.dtb',161412,'e5a9f318317398874a2c8ea85f7c1283171578e7d78ffdac37b545ffa145ff41',219),'dvs':('dvs.dtb',160878,'1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8',42)}
BASE_HASHES={'.config':'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777','Module.symvers':'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6','include/config/kernel.release':'a930537968fdc9287f887c23d1a3183aa98a86319d4e0333e2640b4b315162d3','arch/arm64/boot/Image':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'}
CANDIDATES={OUT/'r3-camera-lifecycle-g9dbmzzy/raw-exposure-candidate/fimc-is.ko':'cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f',OUT/'r3-dvs-compatible-oneahpgc/candidate/fimc-is.ko':'d914f0b7815f1925fb9f7c10b61210c5a0b3b0e4f104a73f37a13288d6985df4',OUT/'r3-dvs-compatible-oneahpgc/candidate/is-cis-s5krc1s.ko':'3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a'}
POLL='is-video-ssvc0.c'; POLL_OV='1d16f6f8aa138b2c479690e94b9657c6a24f228f0b487ab0b5fc4a4ac48f41a6'; POLL_DVS='afdcc656309a08215d9312aeb206e2cb2d37facfc9a36be5a36bdc9418be7992'
POLL_OLD=b'ret = is_video_poll(file, vctx, wait);\n\tif (ret)\n\t\tmerr("is_video_poll is fail(%d)", device, ret);'
POLL_NEW=b'ret = is_video_poll(file, vctx, wait);\n\tif (ret & EPOLLERR)\t/* e850: ret is the poll mask (65 = POLLIN|POLLRDNORM), not an error */\n\t\tmerr("is_video_poll is fail(%d)", device, ret);'
PORTS={'/is_sensor0@14400000':(0x14400000,0x14490000),'/is_sensor2@14420000':(0x14420000,0x144b0000)}
FREQ={'cam':{690000,680000,670000,660000,650000},'int':{667000,534000,334000,200000,100000},'mif':{1539000,1352000,1014000,845000,676000,546000,421000}}
# These exact domain values were observed in the student's 01:06 acceptance ZIP; not guessed OPPs.

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def cell(*n):return struct.pack('>'+('I'*len(n)),*n)
def safe_name(n):
    p=PurePosixPath(n);need(not p.is_absolute() and str(p)==n and all(re.fullmatch(r'[A-Za-z0-9_.+@-]+',x) and x not in ('.','..') for x in p.parts),'Unsafe path '+n);return n
def regular(p,limit=CAP):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Missing/unsafe/oversize '+str(p));return p.read_bytes()
def checked(p,h,limit=CAP):
    b=regular(p,limit);need(sha(b)==h,'Identity mismatch '+str(p));return b
def run(*a,timeout=180):
    r=subprocess.run([str(x) for x in a],env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),capture_output=True,timeout=timeout)
    need(r.returncode==0,'Command RC '+str(r.returncode)+' '+str(a[0])+': '+r.stderr.decode(errors='replace')[-1200:]);need(len(r.stdout)<=SOURCE_CAP,'Command output bound');return r.stdout
def git(tree,*a):return run('git','-C',tree,*a)
def members(raw,kind,count):
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        ms=t.getmembers();ns=[safe_name(m.name) for m in ms]
        need(len(ms)==count and len(set(ns))==len(ns) and all(m.isfile() and 0<=m.size<CAP for m in ms) and sum(m.size for m in ms)<CAP,'Package inventory')
        m=json.load(t.extractfile('manifest.json'));need(m['kind']==kind and set(ns)==set(m['files'])|{'manifest.json'},'Package manifest contract')
        f={n:t.extractfile(n).read() for n in m['files']}
    need(all([len(b),sha(b)]==m['files'][n] for n,b in f.items()),'Package member hash');return f

def parse_fdt(raw):
    need(len(raw)>=40,'FDT short header');h=struct.unpack_from('>10I',raw)
    magic,total,so,st,ro,v,last,cpu,ss,sz=h
    need(magic==0xd00dfeed and v==17 and last<=17 and 40<=ro<=so and so%4==0 and st>=so+sz and st+ss<=total<=len(raw),'FDT header/layout')
    reserve=[];i=ro
    while True:
        need(i+16<=so,'FDT reserve bounds');a,b=struct.unpack_from('>QQ',raw,i);i+=16
        if a==b==0:break
        reserve.append((a,b))
    strings=raw[st:st+ss];i=so;end=so+sz;stack=[];nodes={};pos={};finished=False
    def cstring(b,j,lim):
        k=b.find(b'\0',j,lim);need(k>=0,'FDT string bounds');return b[j:k].decode('ascii'),k+1
    while i<end:
        need(i+4<=end,'FDT token truncated');off=i;tok=struct.unpack_from('>I',raw,i)[0];i+=4
        if tok==1:
            n,j=cstring(raw,i,end);i=(j+3)&~3;need(i<=end,'FDT name pad')
            if stack:pos.setdefault(stack[-1],off);need(n and '/' not in n,'FDT child name');p=stack[-1].rstrip('/')+'/'+n
            else:need(n=='' and not nodes,'FDT root');p='/'
            need(p not in nodes,'Duplicate FDT node');nodes[p]={};stack.append(p)
        elif tok==2:
            need(stack,'FDT end-node nesting');pos.setdefault(stack[-1],off);stack.pop()
        elif tok==3:
            need(stack and i+8<=end,'FDT prop header');l,no=struct.unpack_from('>II',raw,i);i+=8;need(no<ss and i+l<=end,'FDT prop bounds');n,_=cstring(strings,no,ss);p=stack[-1];need(p not in pos and n not in nodes[p],'Duplicate or late FDT property');nodes[p][n]=raw[i:i+l];i=(i+l+3)&~3;need(i<=end,'FDT prop pad')
        elif tok==4:continue
        elif tok==9:
            need(not stack and i==end,'FDT END mismatch');finished=True;break
        else:raise RuntimeError('Unknown FDT token '+str(tok))
    need(finished and '/' in nodes,'Missing FDT END/root');return h,reserve,nodes,pos

def profile_check(nodes,sid):
    n=nodes['/is_sensor1@14410000'];need(n.get('compatible')==b'samsung,exynos-is-sensor\0' and n.get('id')==cell(1) and n.get('csi_ch')==cell(1) and n.get('scenario')==cell(0) and n.get('status') in (b'ok\0',b'okay\0'),'Active sensor1 differs')
    need(nodes['/exynos_is@14440000/vender'].get('front_sensor_id')==cell(sid),'Sensor variant differs')
    sym=nodes['/__symbols__'];need(sym.get('is_sensor1')==b'/is_sensor1@14410000\0','Sensor1 symbol differs')
    for p,(csi,phy) in PORTS.items():
        x=nodes[p];need(x.get('compatible')==b'samsung,exynos-is-sensor\0' and x.get('reg')==cell(0,csi,0x1000,0,phy,0x10000) and not any(k in x for k in ('id','scenario','csi_ch')) and 'status' not in x,'Unused-port contract differs '+p)
        # No unrelated consumer may reference either port or its descendant phandles.
        subtree={q for q in nodes if q==p or q.startswith(p+'/')};ph={v for q in subtree for k,v in nodes[q].items() if k in ('phandle','linux,phandle')};need(ph and all(len(v)==4 for v in ph),'Port phandle contract')
        for q,props in nodes.items():
            if q in subtree:continue
            for k,b in props.items():
                # Conservative numeric-cell check: reject any possible reference rather than silently disable a dependency.
                if len(b)%4==0 and k not in ('phandle','linux,phandle'):
                    need(not any(b[j:j+4] in ph for j in range(0,len(b),4)),'Possible inactive-port phandle reference '+q+'/'+k)
    regs=sorted(int.from_bytes(x['reg'],'big') for p,x in nodes.items() if re.fullmatch(r'/cpus/cpu@[^/]+',p))
    need(regs==[0,1,2,3,256,257,258,259],'CPU8 PSCI map differs')

def disable_ports(raw,sid):
    h,r,n,pos=parse_fdt(raw);profile_check(n,sid)
    _,total,so,st,ro,v,last,cpu,ss,sz=h
    # The original status string is used by active sensor1; insert only two status properties.
    strings=raw[st:st+ss];nameoff=strings.find(b'status\0');need(nameoff>=0,'FDT status string absent')
    prop=cell(3,9,nameoff)+b'disabled\0'+b'\0'*3
    q=raw
    for i in sorted((pos[p] for p in PORTS),reverse=True):q=q[:i]+prop+q[i:]
    growth=2*len(prop);q=bytearray(q);struct.pack_into('>I',q,4,total+growth);struct.pack_into('>I',q,12,st+growth);struct.pack_into('>I',q,36,sz+growth);q=bytes(q)
    nh,nr,nn,_=parse_fdt(q);expected={k:dict(x) for k,x in n.items()}
    for p in PORTS:expected[p]['status']=b'disabled\0'
    need(nn==expected and nr==r and nh[5:9]==h[5:9] and nh[2]==h[2] and nh[4]==h[4] and len(q)==len(raw)+growth and nh[1]==total+growth and nh[3]==st+growth and nh[9]==sz+growth,'Unexpected FDT delta')
    need(q[nh[3]:nh[3]+nh[8]]==strings,'FDT string table changed')
    return q

def poll_candidate(ov,dvs):
    need(sha(ov)==POLL_OV and sha(dvs)==POLL_DVS,'Poll source identity mismatch')
    need(ov.count(POLL_OLD)==1 and dvs.count(POLL_NEW)==1,'Poll anchor differs')
    new=ov.replace(POLL_OLD,POLL_NEW,1)
    # The reference changed only this poll predicate, not capture or buffer return semantics.
    need(new.replace(POLL_NEW,POLL_OLD,1)==ov,'Poll delta not isolated');return new

def table_review(raw):
    need(sha(raw)==DTS_SHA,'Original board DVFS source differs')
    s=re.sub(r'/\*.*?\*/','',raw.decode(),flags=re.S)
    start=s.index('\tis_dvfs {');end=s.index('\n\t};',start);s=s[start:end]
    macro={k:int(v) for k,v in re.findall(r'(?m)^\s*#define\s+(DVFS_\w+)\s+(\d+)\s*$',s)};need(len(macro)==18,'DVFS table macro count differs')
    rows={}
    for n,v in re.findall(r'(?m)^\s*(\w+_(?:cam|mif|int|hpg))\s*=\s*<([A-Z0-9_]+)>;',s):
        need(n not in rows and (v.isdecimal() or v in macro),'Unknown/duplicate DVFS cell');rows[n]=int(v) if v.isdecimal() else macro[v]
    need(len(rows)>150 and rows.get('max_mif')==1794000 and rows.get('ext_front_mif')==1794000 and rows.get('max_cam')==690000 and rows.get('max_int')==667000,'Vendor DVFS table contract')
    unsupported={n:v for n,v in rows.items() if n.rsplit('_',1)[1] in FREQ and v not in FREQ[n.rsplit('_',1)[1]]}
    need(unsupported and set(unsupported.values())=={1794000},'Unexpected unsupported board rates')
    return {'kind':'REVIEW_ONLY_NOT_FOR_BOOT','unit':'kHz','observed_available':{k:sorted(v) for k,v in FREQ.items()},'vendor_rows':rows,'unsupported':unsupported,'reason':'Actual RAW path does not own standalone QoS. Do not restore table, force max, or select chain scenario until QoS lifecycle and devfreq range are reviewed.'}

def source_read(tree,n):
    safe_name(n);p=tree/n;need(p.resolve()==tree.resolve()/n,'Redirected source '+n);return regular(p,PER_FILE)
def grep_paths(tree,pattern,scope):
    r=subprocess.run(['git','-C',str(tree),'grep','-l','-I','-E','-e',pattern,'--',*scope],env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),capture_output=True,timeout=120)
    need(r.returncode in (0,1) and len(r.stdout)<128*1024,'Targeted source grep failed');return sorted(set(safe_name(x) for x in r.stdout.decode().splitlines()))

def residual_sources():
    # Only missing decision-critical implementation files, not a new whole-tree inventory.
    jobs=[('gpu_timeout',SRC,r'No OPPs found in device tree|Scaling timeouts using|gpu_cl_pmqos_table_size', ['drivers/gpu/arm/b_r38p1']),('gpu_vendor',SRC,r'gpu_dvfs_table|gpu_min_clock|gpu_max_clock', ['drivers/gpu/arm/exynos','drivers/gpu/arm/b_r38p1/platform']),('smp_stop',SRC,r'dbg_snapshot_ipi_stop|register_trace_android_vh_ipi_stop|trace_android_vh_ipi_stop|dbg_snapshot_save_context', ['drivers/soc/samsung','drivers/samsung','arch/arm64/kernel/smp.c']),('camera_qos',OV,r'^#define[[:space:]]+START_DVFS_LEVEL|^#define[[:space:]]+is_pm_qos_(add|remove|update)_request|^int is_hw_dvfs_init|DECLARE_DVFS_DT|IS_SN_EXT_FRONT', [CAM]),('wlbt_firmware',SRC,r'MX140_FW_BASE_DIR|MX140_FW_NAME|request_firmware\(', ['drivers/misc/samsung/scsc/mx140_file.c','drivers/misc/samsung/scsc/mx140_file.h','drivers/misc/samsung/scsc_bt','drivers/net/wireless/scsc']),('usb_host',SRC,r'xhci_exynos|vbus-supply|usb-role-switch|id-gpio|vbus-gpio', ['drivers/usb/host/xhci-exynos.c','arch/arm64/boot/dts/exynos/board/erd/s5e3830-erd3830.dts','arch/arm64/boot/dts/exynos/board/erd/s5e3830-board_common.dtsi'])]
    files={};report={};total=0
    for label,tree,pat,scope in jobs:
        names=grep_paths(tree,pat,scope);report[label]={'matched':names,'missing':not names,'omitted':{}}
        if len(names)>48:
            report[label]['omitted']['scope']='match count exceeds reviewed cap';continue
        for n in names:
            if not n.endswith(('.c','.h','.dts','.dtsi')):continue
            p=tree/n
            if p.is_file() and p.stat().st_size>PER_FILE:
                report[label]['omitted'][n]='per-file bound';continue
            b=source_read(tree,n);key='source/'+label+'/'+n
            if total+len(b)>SOURCE_CAP:
                report[label]['omitted'][n]='total source bound';continue
            total+=len(b);files[key]=b
    return files,report

def archive(dst,files,meta):
    need('manifest.json' not in files and sum(map(len,files.values()))<=RESULT_CAP,'Result bounds')
    mf=dict(meta,files={n:[len(b),sha(b)] for n,b in files.items()});payload=dict(files,**{'manifest.json':(json.dumps(mf,sort_keys=True,indent=2)+'\n').encode()})
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for n,b in payload.items():z.writestr(safe_name(n),b)
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None and len(z.namelist())==len(payload) and set(z.namelist())==set(payload) and all(z.read(n)==b for n,b in payload.items()),'ZIP roundtrip')

def main():
    need(len(sys.argv)==1 and os.geteuid()!=0,'Run ordinary WSL: python3 -I e850-residual-stabilization.py')
    work=Path(tempfile.mkdtemp(prefix='e850-residual-stabilization-'+time.strftime('%Y%m%d-%H%M%S')+'-',dir=P));session=work/'session.log';files={};rc=0
    with session.open('x',encoding='utf-8',buffering=1) as log:
        def note(x):print(x,flush=True);print(x,file=log,flush=True)
        try:
            for tree in (SRC,OV,DVS):need(git(tree,'rev-parse','HEAD').decode().strip()==HEAD,'Source HEAD differs '+str(tree))
            need(sha(git(SRC,'diff','--no-ext-diff','--no-textconv','--binary','HEAD'))==DELTA and not git(SRC,'ls-files','--others','--exclude-standard').strip(),'Baseline source differs')
            for n,h in BASE_HASHES.items():checked(BASE/'build'/n,h)
            for p,h in CANDIDATES.items():checked(p,h)
            note('RETAINED_BASELINE_AND_CAMERA_IDENTITIES_PASS')
            auto=members(checked(P/AUTO,AUTO_SHA),'AUTONOMOUS_PLATFORM_CANDIDATE_NOT_INSTALLED',29);dvs=members(checked(P/DVS_PKG,DVS_SHA),'HOST_ONLY_NOT_FOR_INSTALL',8)
            # Both variants must pass exact binary validation before either is emitted as a candidate.
            new={}
            for key,src in [('ov5647',auto),('dvs',dvs)]:
                n,size,h,sid=DTBS[key];raw=src[n];need(len(raw)==size and sha(raw)==h,'DTB identity '+key);new[key]=disable_ports(raw,sid)
            for key,b in new.items():
                fn=key+'-inactive-ports-candidate.dtb';(work/fn).write_bytes(b);files[fn]=b;note('DT_CANDIDATE '+key+' bytes='+str(len(b))+' SHA256='+sha(b)+' CRC32=%08x'%(binascii.crc32(b)&0xffffffff))
            note('BOTH_DT_INACTIVE_SENSOR_PORTS_ONLY_DELTA_PASS; NOT_FOR_BOOT_OR_INSTALL')
            ov=source_read(OV,CAM+POLL);d=source_read(DVS,CAM+POLL);newpoll=poll_candidate(ov,d)
            patch=''.join(difflib.unified_diff(ov.decode().splitlines(True),newpoll.decode().splitlines(True),fromfile='a/'+CAM+POLL,tofile='b/'+CAM+POLL)).encode();files['private-ov-poll-candidate.patch']=patch;note('OV_POLL_MASK_SOURCE_CANDIDATE_READY; DVS_ALREADY_FIXED; no build')
            rows=table_review(source_read(SRC,DTS));files['dvfs-table-review.json']=(json.dumps(rows,sort_keys=True,indent=2)+'\n').encode();note('CAMERA_DVFS_UNSUPPORTED_VENDOR_ROWS='+str(len(rows['unsupported']))+'; raw QoS ownership must be fixed before table activation')
            source,report=residual_sources();files.update(source);files['remaining-source-index.json']=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
            for k,v in report.items():note('DECISION_SOURCE '+k+' '+str(len(v['matched']))+' matches; missing='+str(v['missing'])+' omitted='+str(len(v['omitted'])))
            note('RESIDUAL_HOST_CANDIDATES_READY_NOT_FOR_INSTALL; no build or board I/O')
        except Exception as e:note('STOP: '+str(e));rc=1
        note('RESULT '+str(work)+'.zip')
    files['session.log']=session.read_bytes();archive(Path(str(work)+'.zip'),files,{'kind':'PRIVATE_HOST_RESULT','rc':rc,'installation':'NOT_AUTHORIZED','runtime':'NOT_RUN'})
    return rc
if __name__=='__main__':sys.exit(main())

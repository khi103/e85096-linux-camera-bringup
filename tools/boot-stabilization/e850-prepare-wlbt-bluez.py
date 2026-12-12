#!/usr/bin/env python3
"""Host-only native BlueZ HCI candidate + retained WLBT firmware/dependency plan.
No source/old build modification, target I/O, firmware loading, install or reboot.
Actual vendor Kconfig, code scope, ABI and exports must pass before packaging.
"""
import hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OUT=Path.home()/'soc-project/linux510-out-base'
LOG='e850-wlbt-firmware-20261212-155924-6atl6bfy.log'
LOG_SHA='cee71ce0bbb3618091ea5e28567b999c5226d452854ba8c91c4f1ec73b54c08d'
FW=OUT/'r3-wlbt-firmware-3zdk8gm5/wlbt-firmware-host-only.tar.gz'
FW_SHA='775450bb074237ac2577fee11a8a8143258d465a0b5ca5617e79ba273df56c7c'
VENDOR_SHA='083e38d1eb4d6907951af5314d3362b80d5cfc9e70077d0ec5e55711dc7155e1'
LP_SHA='a3fc715e2cec6396af53d0771930f55e2df52186ffdd941f5685e0dd1284cd3f'
EVID='e850-r3-integration-20261209-134150-bf2663.zip'
EVID_SHA='104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9'
HELPER='e850-ethernet-pair-build.py'
HELPER_SHA='a464091f3e30d1bd2c3375cc591742009dea3884d18d63ad8737bfe8debd3d7f'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
VERMAGIC=REL+' SMP preempt mod_unload modversions aarch64'
BT='drivers/misc/samsung/scsc_bt'
KEY='CONFIG_SCSC_BT_BLUEZ'
HCI={'hci_register_dev','hci_unregister_dev','hci_recv_frame'}
CAP=64*1024*1024

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,cap=CAP):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=cap,'Missing/unsafe input '+str(p));return p.read_bytes()
def checked(p,h,cap=CAP):
    b=read(p,cap);need(sha(b)==h,'Identity differs '+str(p));return b
def helper(path):
    b=checked(path,HELPER_SHA,1024*1024);m=types.ModuleType('verified_host_build');m.__file__=str(path);exec(compile(b,str(path),'exec'),m.__dict__);return m

def prior(raw):
    need(sha(raw)==LOG_SHA,'WLBT recovery log differs');s=raw.decode().splitlines()
    need('GPT_LP_VENDOR_EXTENTS_WITHIN_CAPTURED_PREFIX_PASS [[1706500096, 314572800]]' in s and 'LP_METADATA_SHA256 '+LP_SHA in s and 'VENDOR_COPY_SHA256 314572800 '+VENDOR_SHA in s and 'FIRMWARE_NAMES ["mx140.bin"]' in s and 'HCF_COUNT 6' in s and 'REGDB_PRESENT True' in s and "FIRMWARE_FAMILY_MARKERS mx140.bin ['S612_E3830_C4_Y19W51A']" in s,'Prior extraction evidence incomplete')
    need(any(l.startswith('WLBT_FIRMWARE_HOST_CANDIDATE_READY_NOT_FOR_INSTALL ') and l.endswith(' SHA256='+FW_SHA) for l in s) and s[-2]=='HOST_ONLY_COMPLETE; RF/firmware ABI and Debian Bluetooth HCI/runtime unverified' and not any(l.startswith('STOP:') for l in s),'Prior firmware recovery not established')

def firmware(raw,expected=FW_SHA):
    need(sha(raw)==expected,'Firmware tar identity differs')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        ms=t.getmembers();names=[m.name for m in ms]
        need(2<=len(ms)<=513 and len(names)==len(set(names)) and 'manifest.json' in names and all(m.isfile() and 0<m.size<=16*1024*1024 for m in ms) and sum(m.size for m in ms)<=CAP,'Unsafe firmware tar inventory')
        need(all(n=='manifest.json' or (n.startswith('vendor/etc/wifi/') and all(re.fullmatch(r'[A-Za-z0-9_.+-]+',x) and x not in ('.','..') for x in n.split('/'))) for n in names),'Unsafe firmware path')
        mf=json.load(t.extractfile('manifest.json'));need(mf['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and mf['runtime']=='NOT_RUN' and mf['vendor_sha256']==VENDOR_SHA and mf['lp_metadata_sha256']==LP_SHA and mf['firmware_names']==['mx140.bin'] and mf['hcf_count']==6 and mf['regdb_present'] is True and set(names)==set(mf['files'])|{'manifest.json'},'Firmware manifest differs')
        f={n:t.extractfile(n).read() for n in mf['files']}
    need(all([len(b),sha(b)]==mf['files'][n] for n,b in f.items()),'Firmware member identity differs')
    need(len([n for n in f if n.endswith('.hcf')])==6 and 'vendor/etc/wifi/slsi_reg_database.bin' in f and b'S612_E3830_C4_Y19W51A' in f['vendor/etc/wifi/mx140.bin'],'Firmware family/HCF/regdb differs')
    return mf

def config(raw):
    d={}
    for l in raw.decode().splitlines():
        if l.startswith('CONFIG_') and '=' in l:k,v=l.split('=',1)
        elif l.startswith('# CONFIG_') and l.endswith(' is not set'):k,v=l[2:-11],'n'
        else:continue
        need(k not in d,'Duplicate config '+k);d[k]=v
    return d

def config_gate(raw):
    d=config(raw)
    for k,v in {'CONFIG_BT':'y','CONFIG_MODULES':'y','CONFIG_MODVERSIONS':'y','CONFIG_SCSC_CORE':'m','CONFIG_SCSC_PLATFORM':'m','CONFIG_SCSC_WLAN':'m','CONFIG_SCSC_BT':'m',KEY:'n'}.items():need(d.get(k)==v,'Baseline config differs '+k)

def config_delta(old,new):
    config_gate(old);a,b=config(old),config(new)
    diff={k:(a.get(k,'n'),b.get(k,'n')) for k in a.keys()|b.keys() if a.get(k,'n')!=b.get(k,'n')}
    need(diff=={KEY:('n','y')},'Unexpected Kconfig delta: '+repr(diff)[:1800])

def scope(paths):
    # Kconfig/default-config/docs may refer to the option; executable/shared
    # source outside this one driver is an unresolved ABI/closure dependency.
    need(paths and len(paths)<=256 and len(paths)==len(set(paths)),'Unexpected option reference inventory')
    allowed=[];outside=[]
    for n in paths:
        need(not n.startswith('/') and all(x not in ('','.','..') for x in n.split('/')),'Unsafe reference path')
        if n.startswith(BT+'/'):allowed.append(n)
        elif Path(n).name.startswith('Kconfig') or n.startswith(('Documentation/','arch/arm64/configs/')):pass
        else:outside.append(n)
    need(not outside,'BLUEZ option affects source outside BT subtree: '+repr(outside))
    need(any(n.endswith(('.c','.h','Makefile','Kbuild')) for n in allowed),'No scoped executable BlueZ implementation found')

def source_contract(b,tree,note):
    paths=b.git(tree,'grep','-l','-w','-e','SCSC_BT_BLUEZ','-e',KEY,'--').decode().splitlines()
    note('BLUEZ_OPTION_REFERENCES '+json.dumps(paths));scope(paths)
    hci=b.git(tree,'grep','-l','-w','-e','hci_register_dev','-e','hci_recv_frame','--',BT).decode().splitlines()
    need(hci and all(n.startswith(BT+'/') for n in hci),'No HCI implementation in scoped driver')
    for n in sorted(set(paths+hci)):
        p=tree/n;need(p.resolve()==tree.resolve()/n,'Redirected source '+n);note('SOURCE '+n+' '+sha(read(p,4*1024*1024)))
    return paths,hci

def symbols(raw):
    rows={}
    for l in raw.decode().splitlines():
        f=l.split();need(len(f) in (4,5) and re.fullmatch(r'0x[0-9a-fA-F]{8}',f[0]) and f[1] not in rows,'Malformed/duplicate export row');rows[f[1]]=(int(f[0],16),f[2],tuple(f[3:]))
    return rows

def own(s):return s==BT+'/scsc_bt' or s=='scsc_bt' or s.endswith('/'+BT+'/scsc_bt')
def split_exports(raw):
    rows=symbols(raw);old={k:(v[0],v[2]) for k,v in rows.items() if own(v[1])}
    need(set(old)=={'scsc_bt_audio_get_paddr_buf','scsc_bt_audio_register','scsc_bt_audio_unregister','scsc_bt_audio_get_rate'},'Original Bluetooth export contract differs')
    need(all(k in rows and rows[k][1]=='vmlinux' for k in HCI),'Built-in HCI exports absent')
    return rows,old,b''.join(l for l in raw.splitlines(keepends=True) if not own(l.split()[2].decode()))
def check_exports(raw,old):
    rows=symbols(raw);need(all(own(v[1]) for v in rows.values()) and {k:(v[0],v[2]) for k,v in rows.items()}==old,'Bluetooth export ABI differs')
def imports(raw,rows,require_hci):
    seen={};owners=set()
    for l in raw.decode().splitlines():
        f=l.split();need(len(f)==2 and re.fullmatch(r'0x[0-9a-fA-F]+',f[0]) and f[1] not in seen,'Malformed/duplicate import');name=f[1];v=int(f[0],16);need(name in rows and rows[name][0]==v and not own(rows[name][1]),'Import CRC/owner differs '+name);seen[name]=v
        owner=rows[name][1]
        if owner!='vmlinux':owners.add(Path(owner).name.replace('-','_'))
    need('module_layout' in seen and (not require_hci or HCI<=seen.keys()),'Missing module layout or native HCI register/receive/unregister imports');return seen,owners

def depnames(s):return set(n.replace('-','_') for n in s.split(',') if n)
def closure(graph,roots,override=None):
    mods=graph['modules'];built=set(graph['builtin']);done=set();active=set();order=[];override=override or {}
    def visit(n):
        if n in built or n in done:return
        need(n not in active and n in mods,'Dependency missing/cycle '+n);active.add(n)
        for k in override.get(n,mods[n]['depends']):visit(k)
        active.remove(n);done.add(n);order.append(n)
    for n in roots:visit(n)
    return order

def evidence(raw):
    need(sha(raw)==EVID_SHA,'STEP48 evidence differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'STEP48 CRC');cfg=z.read('build/config.txt');sym=z.read('build/Module.symvers');g=json.loads(z.read('module-graph.json'))
    config_gate(cfg);need(len(g['modules'])==144 and all(n in g['modules'] for n in ('scsc_bt','scsc_wlan','scsc_mx','scsc_platform_mif')),'Baseline module graph differs');return cfg,sym,g

def package(dst,files,meta):
    need('manifest.json' not in files and 'authorized' not in files,'Reserved package name');data=dict(files);data['manifest.json']=(json.dumps(dict(meta,files={n:[len(b),sha(b)] for n,b in files.items()}),sort_keys=True,indent=2)+'\n').encode()
    with tarfile.open(dst,'x:gz',format=tarfile.USTAR_FORMAT) as t:
        for n,b in data.items():i=tarfile.TarInfo(n);i.size=len(b);i.mode=0o600;t.addfile(i,io.BytesIO(b))
    with tarfile.open(dst,'r:gz') as t:need(len(t.getmembers())==len(data) and set(t.getnames())==set(data) and all(t.extractfile(n).read()==b for n,b in data.items()),'Candidate tar roundtrip')

def main():
    if len(sys.argv)!=1:raise SystemExit('Run without arguments in ordinary WSL')
    need(os.geteuid()!=0,'Do not run as root')
    fd,logpath=tempfile.mkstemp(prefix='e850-wlbt-bluez-'+time.strftime('%Y%m%d-%H%M%S')+'-',suffix='.log',dir=P)
    with os.fdopen(fd,'w',encoding='utf-8',buffering=1) as f:
        def note(s):print(s,flush=True);print(s,file=f,flush=True)
        try:
            prior(checked(P/LOG,LOG_SHA,8192));fw=checked(FW,FW_SHA);fm=firmware(fw);cfg,sym,g=evidence(checked(P/EVID,EVID_SHA,4*1024*1024));rows,oldex,filtered=split_exports(sym)
            b=helper(P/HELPER);delta=b.check_baseline();need(b.OLD/'.config'!=b.S/'.config' and read(b.OLD/'.config')==cfg and read(b.OLD/'Module.symvers')==sym,'Local baseline differs from actual STEP48')
            root=b.OLD/'module-root/lib/modules'/REL;old=g['modules']['scsc_bt'];oldko=root/old['path'];oldraw=checked(oldko,old['sha256']);need(len(oldraw)==old['bytes'],'Original BT module size differs')
            note('RETAINED_FIRMWARE_AND_BT_BASELINE_PASS')
            env=dict(os.environ,PATH=str(b.LLVM)+':'+os.environ['PATH'])
            for k in tuple(env):
                if k.startswith(('KBUILD_','KCONFIG_')) or k in ('MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','ARCH','CROSS_COMPILE','LLVM','LLVM_IAS'):env.pop(k,None)
            for k in ('make','git','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):need(shutil.which(k,path=env['PATH']) is not None,'Missing tool '+k)
            need('r450784e' in b.run(b.LLVM/'clang','--version',env=env).decode() and '14.0.7' in b.run(b.LLVM/'ld.lld','--version',env=env).decode(),'Toolchain differs')
            need(shutil.disk_usage(OUT).free>=12*1024**3,'Need at least 12 GiB free for separate source/build')
            def info(p,k):return b.run('modinfo','-F',k,p,env=env).decode().strip()
            def imp(p,hci):return imports(b.run('modprobe','--dump-modversions',p,env=env),rows,hci)
            oi,od=imp(oldko,False);need(od==depnames(info(oldko,'depends'))==set(old['depends']),'Original BT dependency metadata differs')
            need(not (HCI&oi.keys()) and info(oldko,'name')=='scsc_bt' and info(oldko,'vermagic')==VERMAGIC,'Old BT HCI/name/release differs')
            paths=source_contract(b,b.S,note)
            work=Path(tempfile.mkdtemp(prefix='r3-wlbt-bluez-',dir=OUT));tree=work/'vendor-src';out=work/'build';out.mkdir();lf=work/'build.log';note('WORK '+str(work))
            b.git(b.S,'worktree','add','--detach',tree,b.HEAD);b.git(tree,'apply','--index','--binary','-',data=delta)
            need(b.git(tree,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==delta,'Isolated source delta differs')
            need(source_contract(b,tree,lambda _:None)==paths and all(read(tree/n,4*1024*1024)==read(b.S/n,4*1024*1024) for n in set(paths[0]+paths[1])),'Isolated BT source differs')
            (out/'.config').write_bytes(cfg);b.run(tree/'scripts/config','--file',out/'.config','--enable','SCSC_BT_BLUEZ',env=env)
            cmd=['make','-C',str(tree),'O='+str(out),*b.FLAGS]
            b.build(cmd+['olddefconfig'],env,lf,note);config_delta(cfg,read(out/'.config'));note('BT_BLUEZ_ONLY_CONFIG_CHANGE_PASS')
            b.build(cmd+['-j2','modules_prepare'],env,lf,note);config_delta(cfg,read(out/'.config'));checked(out/'include/config/kernel.release',b.HASHES['include/config/kernel.release']);(out/'Module.symvers').write_bytes(filtered)
            mod=tree/BT;b.build(cmd+['M='+str(mod),'-j2','modules'],env,lf,note);config_delta(cfg,read(out/'.config'));checked(out/'include/config/kernel.release',b.HASHES['include/config/kernel.release']);need(read(out/'Module.symvers')==filtered,'Retained symbol input changed')
            ko=mod/'scsc_bt.ko';newraw=read(ko);need(sha(newraw)!=sha(oldraw),'Candidate identical to old module');check_exports(read(mod/'Module.symvers'),oldex)
            ni,nd=imp(ko,True);need(nd==depnames(info(ko,'depends')) and nd<=od,'Unexpected new Bluetooth module dependency')
            for k in ('name','vermagic','firmware','softdep','signer','sig_id','sig_key','sig_hashalgo'):need(info(ko,k)==info(oldko,k),'Module metadata differs '+k)
            hdr=b.run(b.LLVM/'llvm-readelf','-h',ko,env=env).decode();need('AArch64' in hdr and 'REL (Relocatable file)' in hdr,'Wrong ELF architecture');note('BT_BLUEZ_HCI_IMPORT_CRC_PASS '+str(len(ni))+' '+repr(sorted(HCI)))
            order=closure(g,['scsc_wlan','scsc_bt'],{'scsc_bt':sorted(nd)});mods={}
            for n in order:
                if n=='scsc_bt':continue
                v=g['modules'][n];raw=checked(root/v['path'],v['sha256']);need(len(raw)==v['bytes'],'Retained dependency size differs '+n);mods[n]=v
            need(b.check_baseline()==delta and b.git(tree,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==delta and checked(FW,FW_SHA)==fw,'Original artifacts or candidate source changed')
            note('WLBT_DEPENDENCY_CLOSURE_PASS '+json.dumps(order));dest=work/'wlbt-bluez-host-only.tar.gz';meta={'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','release':REL,'new_module':{'name':'scsc_bt','bytes':len(newraw),'sha256':sha(newraw),'depends':sorted(nd),'imports':len(ni),'exports':len(oldex),'signer':info(ko,'signer')},'firmware_sha256':FW_SHA,'retained_dependencies':mods,'dependency_order':order,'config_delta':{KEY:['n','y']},'rf_compatibility':'NOT_TESTED','firmware_install':'NOT_AUTHORIZED','activation':'Requires reviewed target state, independent recovery, actual firmware path/identity and explicit approval; no automatic radio activation'}
            package(dest,{'scsc_bt.ko':newraw,'wlbt-firmware-host-only.tar.gz':fw,'candidate.config':read(out/'.config')},meta);note('BT_BLUEZ_HOST_BUILD_ABI_PASS '+json.dumps(meta['new_module'],sort_keys=True));note('WLBT_BLUEZ_CANDIDATE_READY_NOT_FOR_INSTALL '+str(dest)+' SHA256='+b.digest(dest));note('HOST_ONLY_COMPLETE; no board I/O or firmware loading');rc=0
        except Exception as e:
            if 'lf' in locals() and lf.is_file():
                with lf.open('rb') as t:t.seek(max(0,lf.stat().st_size-12000));note('BUILD_LOG_TAIL\n'+t.read().decode(errors='replace'))
            note('STOP: '+str(e));rc=1
        note('RESULT '+logpath);return rc
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Preserve remaining private boot-core inputs, using only retained host artifacts.
No target access, build, mount, install, authorization file or public publication.
"""
import ast, gzip, hashlib, io, json, os, re, stat, sys, tarfile, tempfile, time, types, zipfile
from pathlib import Path, PurePosixPath

P = Path('/mnt/c/Users/Public')
OUT = Path.home() / 'soc-project/linux510-out-base'
PREV = 'e850-release-inputs-20261212-174617-qnmawk55.zip'
PREV_SHA = '64e9d42c05d612e4b7919615b500646d17bd30deabc92557a896c147e5ec79b4'
HELPER = 'e850-preserve-release-inputs.py'
HELPER_SHA = '16a213f418140d15d8badf0edfdf34f2b0eea185e9b7689644f35549dcd3eb68'
AUTO = 'e850-autonomous-platform-20261212-013816-9abafe.tar.gz'
AUTO_SHA = '3df1ce9fa7f96d0acb9d03928bda2a68b5dbdf2749acd4eebef49e479e6bb221'
ACTUAL = 'e850-autonomous-trial-20261212-014705-9c58b9.zip'
ACTUAL_SHA = 'e0827ec22227fc1137d1a29ea94f2cd7512d9af6ad091172290baf84eb1439cd'
PREP = 'e850-prepare-autonomous-platform.py'
PREP_SHA = 'd9563f56afadb38d9833c68aab762942bd7efaaa27feff3cd8f061c2ba008e93'
INSTALL = 'e850-install-autonomous-trial.py'
INSTALL_SHA = '515684eefcfd2f2f8c7f5b6027a923d0ca54cf127dd4476990d9310e6e1ca5de'
SNAP_SCRIPT = 'e850-step54-tmu-init.py'
SNAP_SCRIPT_SHA = '8fb4846b5576b32a2458bae25c4d37fe53d9edbe3f88f4fcce33ae78824c15d0'
HEAD = '3b6b9ca5103485746684be1921bc01c0c04c8420'
REL = '5.10.157-debian-r3-g3b6b9ca51034-dirty'
EMS = 'kernel/sched/ems/'
CORE_DIR = 'r3-core-repair-8ijpejep'
CORE_FULL = 'c1195544c6426d5e773b40bff340b330845942b656f1a8f1ddbdd19c27a4fef6'
CORE_COMPACT = '5bea974116876c48b8634500eb447ae0f5a185f4d2d81bf1f3eac0894cab44c5'
CORE_FILES = {'sysbusy.c':'57b2422d0c09b36855ac006b51d0558479a1ac613a4a884cf459af2e5dfe53e5',
              'profile.c':'1be0432a5d49b1caf606cd3743fc275ac7c1f337139f004d4665b02500800496'}
TMU_PREP = 'r3-tmu-repair-it7oygur'
TMU_DIR = 'r3-tmu-repair-it7oygur-resume'
TMU_FULL = '16f7fa8cbb7ab544f66cc70b79ffb8ac67fa35e65d6941f5a229ce0ac3f396fa'
TMU_COMPACT = 'f88e2bdda5c7f698901efc40e9809f57475672086429bb27c4e369bbfd3932ad'
TMU_SRC = 'be616bfbbc28ab97950589b60027bc774da8486010d1a4373fe6eebe13eaf291'
TMU_MAKE = '783f618f93e277132e32fa4c141775c8de6271cfa95fa56dd0a6cc0cfe1e0a1e'
SNAP_DIR = 'r3-tmu-init-h00p_hcg'
SNAP_SHA = 'bc525d6da8fbafac7247755c8f7287c67d127f9d6db67741acfbd4945e63f020'
INITRD_SHA = '43f55b3e12f592c9528ee30ceca8588ce8d25c5fbe555999f726522475e3bbc9'
IMAGE_SHA = '7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'
MAX = 64*1024*1024


def need(ok, msg):
    if not ok: raise RuntimeError(msg)


def sha(b): return hashlib.sha256(b).hexdigest()


def ident(b): return [len(b),sha(b)]


def load_helper(root):
    p=root/HELPER
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==15731,'previous helper path/size')
    b=p.read_bytes();need(sha(b)==HELPER_SHA,'previous helper identity')
    m=types.ModuleType('verified_release_helper'); m.__file__=str(p)
    exec(compile(b,str(p),'exec'),m.__dict__)
    return m


def prior(h,root):
    h.digest(root,PREV,PREV_SHA)
    with zipfile.ZipFile(root/PREV) as z:
        m=json.loads(z.read('manifest.json')); ns=z.namelist()
        need(z.testzip() is None and len(ns)==52 and len(ns)==len(set(ns)) and set(ns)==set(m['files'])|{'manifest.json'},'previous ZIP inventory')
        need(m['kind']=='PRIVATE_RELEASE_INPUTS_NOT_FOR_PUBLICATION_OR_INSTALL' and m['runtime']=='NOT_RUN' and all(v['status']!='BLOCKED' for v in m['sections'].values()),'previous collection incomplete')
        need(all(ident(z.read(n))==v for n,v in m['files'].items()),'previous member identity')
        return z.read('kernel-base/build/.config'), z.read('kernel-base/build/Module.symvers')


def build_meta(h,build,basecfg):
    data={n:h.textbytes(h.regular(build,n,h.MAX_TEXT).read_bytes()) for n in ('.config','Module.symvers','include/config/kernel.release')}
    need(data['include/config/kernel.release'].decode().strip()==REL,'release mismatch')
    need(not h.semantic(basecfg,data['.config']),'unexpected core config change')
    return {'build/'+n:b for n,b in data.items()}


def exports(raw,owner):
    out={}
    for l in raw.decode().splitlines():
        f=l.split();need(len(f) in (4,5) and re.fullmatch(r'0x[0-9a-fA-F]{8}',f[0]),'invalid export row')
        if f[2].split('/')[-1]==owner:
            need(f[1] not in out,'duplicate export')
            out[f[1]]=(f[0],*f[3:])
    return out


def core(h,out,basecfg,basesym):
    w=out/CORE_DIR
    need(w.is_dir() and w.resolve()==w,'missing core workspace')
    tree=w/'vendor-src'
    for n,v in CORE_FILES.items():h.digest(tree,EMS+n,v)
    fullid=h.digest(tree,EMS+'ems.ko',CORE_FULL)
    patch,extra=h.snapshot(tree,HEAD,None,lambda n:n.startswith((EMS,'drivers/media/platform/exynos/camera/','arch/arm64/boot/dts/','include/dt-bindings/camera/')) and n.endswith(('.c','.h','.dts','.dtsi')))
    raw=h.regular(tree,EMS+'Module.symvers',h.MAX_TEXT).read_bytes()
    ex=exports(raw,'ems');need(len(ex)==19 and ex==exports(basesym,'ems'),'EMS export ABI differs')
    data={'source.patch':patch,'provider/Module.symvers':h.textbytes(raw),**build_meta(h,w/'build',basecfg)}
    data.update({'untracked/'+n:b for n,b in extra.items()})
    return data,{'status':'CAPTURED_PRIVATE','base_commit':HEAD,'patch_sha256':sha(patch),'full_module':fullid,'source_anchors':CORE_FILES,'untracked_count':len(extra),'compact_module_sha256':CORE_COMPACT}


def thermal(h,out,basecfg,basesym):
    w=out/TMU_DIR
    d=w/'thermal/samsung'
    h.digest(w,'thermal/samsung/exynos_tmu_v2.c',TMU_SRC)
    h.digest(w,'thermal/samsung/Makefile',TMU_MAKE)
    fullid=h.digest(w,'thermal/samsung/exynos_thermal.ko',TMU_FULL)
    need(h.digest(w,'exynos_thermal.ko',TMU_COMPACT)[0]==179616,'compact thermal size differs')
    data=build_meta(h,out/TMU_PREP/'build',basecfg)
    # Source directory and its direct parent header copies are the reviewed external closure.
    sources=[p for p in d.iterdir() if p.suffix in ('.c','.h') or p.name in ('Makefile','Kconfig','Kbuild')]
    parents=[p for p in d.parent.iterdir() if p.suffix=='.h']
    need(len(sources)<=40 and len(parents)==3 and any(p.name=='thermal_netlink.h' for p in parents),'missing/oversized external thermal header closure')
    need({'exynos_tmu_v2.c','exynos_acpm_tmu.c','cpu_cooling.c','Makefile'}<={p.name for p in sources},'thermal source closure incomplete')
    for p in sources+parents:
        n=p.relative_to(w).as_posix();h.safe_source_name(n)
        data['external/'+n]=h.textbytes(h.regular(w,n,h.MAX_TEXT).read_bytes())
    raw=h.regular(w,'thermal/samsung/Module.symvers',h.MAX_TEXT).read_bytes()
    need(len(exports(raw,'exynos_thermal'))==5 and exports(raw,'exynos_thermal')==exports(basesym,'exynos_thermal'),'thermal export ABI differs')
    data['provider/Module.symvers']=h.textbytes(raw)
    # GPU provider remains in the input symbol table, not rebuilt with the TMU.
    need(len(exports(data['build/Module.symvers'],'gpu_cooling'))==8 and exports(data['build/Module.symvers'],'gpu_cooling')==exports(basesym,'gpu_cooling'),'GPU export ABI differs')
    return data,{'status':'CAPTURED_PRIVATE','full_module':fullid,'compact_module_sha256':TMU_COMPACT,'source_sha256':TMU_SRC,'makefile_sha256':TMU_MAKE,'parent_headers':len(parents)}


def literal(tree,name):
    nodes=[n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    need(len(nodes)==1,'literal source anchor '+name)
    return ast.literal_eval(nodes[0])


def snapshot(h,out,root):
    w=out/SNAP_DIR; mid=h.digest(w,'snapshot.ko',SNAP_SHA)
    need(mid[0]==16712,'snapshot size')
    raw=h.regular(root,SNAP_SCRIPT,h.MAX_TEXT).read_bytes();need(sha(raw)==SNAP_SCRIPT_SHA,'snapshot helper identity')
    expected=literal(ast.parse(raw),'SOURCE').encode()
    src=h.regular(w,'e850_tmu_init_read.c',h.MAX_TEXT).read_bytes();need(src==expected,'snapshot source differs')
    make=h.regular(w,'Makefile',h.MAX_TEXT).read_bytes();need(make.startswith(b'obj-m := e850_tmu_init_read.o\nccflags-y += -I'),'snapshot Makefile differs')
    return {'e850_tmu_init_read.c':h.textbytes(src),'Makefile':h.textbytes(make)}, {'status':'CAPTURED_PRIVATE','module':mid,'source_sha256':sha(src),'note':'absolute include path is historical, not a new-host build instruction'}


def auto_members(h,root):
    h.digest(root,AUTO,AUTO_SHA)
    with tarfile.open(root/AUTO,'r:gz') as t:
        ms=t.getmembers(); ns=[m.name for m in ms]
        need(len(ns)==29 and len(ns)==len(set(ns)) and sum(m.size for m in ms)<=160*1024*1024,'autonomous tar inventory/size')
        need(all(m.isfile() and m.size>=0 and h.rel(m.name)==m.name for m in ms),'unsafe autonomous member')
        mf=json.load(t.extractfile('manifest.json'))
        need(mf['kind']=='AUTONOMOUS_PLATFORM_CANDIDATE_NOT_INSTALLED' and mf['service_runtime']=='NOT_RUN' and set(ns)==set(mf['files'])|{'manifest.json'},'autonomous manifest')
        files={n:t.extractfile(n).read() for n in mf['files']}
    need(all(ident(b)==mf['files'][n] for n,b in files.items()),'autonomous member identity')
    return files,mf


def cpio_entries(raw):
    """Read one exact newc archive; never extract, create device nodes or follow links."""
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: b=f.read(MAX+1)
    need(len(b)<=MAX,'uncompressed initramfs bound')
    p=0; seen=set(); rows=[]; contents={}
    while True:
        need(p+110<=len(b) and b[p:p+6]==b'070701','unsupported/truncated CPIO header')
        fields=[int(b[p+6+8*i:p+14+8*i],16) for i in range(13)]
        ino,mode,uid,gid,nlink,mtime,size,devmajor,devminor,rmajor,rminor,nsize,check=fields
        need(0<nsize<=4096 and size<=MAX and check==0,'CPIO bounds/check')
        p+=110; need(p+nsize<=len(b) and b[p+nsize-1]==0,'CPIO name truncation')
        name=b[p:p+nsize-1].decode('utf-8');p=(p+nsize+3)&~3
        need(p+size<=len(b),'CPIO data truncation');data=b[p:p+size];p=(p+size+3)&~3
        if name=='TRAILER!!!':need(size==0 and not any(b[p:]),'unexpected trailing CPIO data');break
        if name.startswith('./'):name=name[2:]
        need(name=='.' or (name and not name.startswith('/') and '\\' not in name and all(x not in ('','.','..') for x in name.split('/')) and not any(ord(x)<32 for x in name)),'unsafe CPIO path')
        need(name not in seen and len(rows)<10000,'duplicate/too many CPIO entries');seen.add(name)
        need(stat.S_IFMT(mode) in (stat.S_IFREG,stat.S_IFDIR,stat.S_IFLNK,stat.S_IFCHR,stat.S_IFBLK,stat.S_IFIFO),'unexpected CPIO type')
        rows.append(dict(path=name,mode=mode,uid=uid,gid=gid,ino=ino,nlink=nlink,mtime=mtime,dev=[devmajor,devminor],rdev=[rmajor,rminor],bytes=size,sha256=sha(data)))
        if stat.S_ISLNK(mode):rows[-1]['link_target']=data.decode('utf-8')
        if stat.S_ISREG(mode):contents[name]=data
    return rows,contents


def boot(h,files,mf):
    raw=files['boot-kit/trial-initramfs.cpio.gz'];need(ident(raw)==[2764600,INITRD_SHA],'trial initramfs identity')
    need(ident(files['boot/Image-r3'])==[46926148,IMAGE_SHA],'base Image identity')
    rows,data=cpio_entries(raw)
    need(all(any(PurePosixPath(n).name==name and sha(b)==digest for n,b in data.items()) for name,digest in [('ems.ko',CORE_COMPACT),('exynos_thermal.ko',TMU_COMPACT)]),'embedded repaired core module identities')
    keep={}; excluded=[]
    # Only boot code, plans, and hash lists. No passwd/shadow, raw device data,
    # binary modules, firmware, busybox, or whole image in the returned archive.
    for n,b in data.items():
        name=PurePosixPath(n).name
        selected=(n=='init' or name.endswith(('.sh','.py','.plan','.sha256')) or name in ('sha256.txt','modules.order','modules.dep') or (n.startswith(('bin/','sbin/','etc/')) and b.startswith(b'#!')))
        if selected:
            try:h.safe_source_name(n);keep['initramfs-text/'+n]=h.textbytes(b)
            except RuntimeError:excluded.append(n)
    need('initramfs-text/init' in keep,'init script not captured')
    keep['initramfs-inventory.json']=(json.dumps(rows,sort_keys=True,indent=2)+'\n').encode()
    # Exact boot-kit text: package is a previously verified source, not executable.
    for n,b in files.items():
        if n.startswith('boot-kit/') and PurePosixPath(n).suffix in ('.sh','.py','.txt','.json'):
            h.safe_source_name(n);keep['package-text/'+n]=h.textbytes(b)
    keep['autonomous-manifest.json']=(json.dumps(mf,sort_keys=True,indent=2)+'\n').encode()
    return keep,{'status':'CAPTURED_PRIVATE','initramfs_identity':ident(raw),'cpio_entries':len(rows),'text_entries':sum(n.startswith('initramfs-text/') for n in keep),'excluded_text_paths':excluded,'binary_policy':'identity only; not independent image reconstruction'}


def installed_manifest(h,root):
    h.digest(root,ACTUAL,ACTUAL_SHA)
    with zipfile.ZipFile(root/ACTUAL) as z:
        need(z.testzip() is None,'autonomous trial CRC')
        raw=z.read('deployment-manifest.json');need(sha(raw)=='4bc554459fcb38c9d48c9453643686edf688c54157c01725624326cfa56d19f4','installed manifest identity')
        return json.loads(raw)


def service(h,root,files,mf):
    # Use only two exact previously successful source-only functions. Never call
    # the install controller, context(), worker(), service activation or main().
    pre=h.regular(root,PREP,h.MAX_TEXT).read_bytes();inst=h.regular(root,INSTALL,h.MAX_TEXT).read_bytes()
    need(sha(pre)==PREP_SHA and sha(inst)==INSTALL_SHA,'autonomous script identity')
    pt=ast.parse(pre);it=ast.parse(inst)
    prep=types.SimpleNamespace(**{n:literal(pt,n) for n in ('STARTUP','UNIT','KO_SHA','SNAP_SHA')})
    # ORDER is a fixed literal followed by .split() in the verified script.
    orders=[n.value for n in pt.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ORDER' for t in n.targets)]
    need(len(orders)==1 and isinstance(orders[0],ast.Call) and isinstance(orders[0].func,ast.Attribute) and orders[0].func.attr=='split' and not orders[0].args and not orders[0].keywords,'order source anchor')
    prep.ORDER=ast.literal_eval(orders[0].func.value).split()
    names={'once','adapt'}; nodes=[n for n in it.body if isinstance(n,ast.FunctionDef) and n.name in names]
    need({n.name for n in nodes}==names,'pure source adapter anchors')
    env={'need':need,'sha':sha,'json':json,'AUTH':literal(it,'AUTH')}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'verified adapter functions only','exec'),env)
    args=json.loads(files['deployment/opt/e850-platform/startup-plan.json'])['bootargs']
    adapted=env['adapt'](prep,files,mf,args)
    actual=installed_manifest(h,root)
    need({n:ident(b) for n,b in adapted.items()}==actual,'actual installed deployment identities differ')
    # Authorization data and module binaries must NOT be copied into the archive.
    data={n:h.textbytes(adapted[n]) for n in ('startup.py','startup-plan.json','e850-platform.service')}
    data['installed-identities.json']=(json.dumps({n:v for n,v in actual.items() if n!='authorized'},sort_keys=True,indent=2)+'\n').encode()
    return data,{'status':'CAPTURED_PRIVATE','installed_text_identity_verified':True,'authorization':'not included','rootfs_package_inventory':'final live inventory not captured'}


def collect(h,out,root):
    cfg,sym=prior(h,root); files={}; summary={}
    def run(label,job):
        try:
            data,meta=job(); h.add(files,label,data);summary[label]=meta;print('CAPTURED',label,flush=True)
        except Exception as e:
            summary[label]={'status':'BLOCKED','reason':str(e)[:500]};print('BLOCKED',label,str(e)[:500],flush=True)
    run('ems',lambda:core(h,out,cfg,sym));run('thermal',lambda:thermal(h,out,cfg,sym));run('snapshot',lambda:snapshot(h,out,root))
    try: af,mf=auto_members(h,root)
    except Exception as e:
        for n in ('boot','installed-service'):summary[n]={'status':'BLOCKED','reason':str(e)[:500]}
    else:
        run('boot',lambda:boot(h,af,mf));run('installed-service',lambda:service(h,root,af,mf))
    return files,summary


def main():
    need(len(sys.argv)==1 and os.geteuid()!=0,'ordinary WSL only; no arguments')
    folder=Path(tempfile.mkdtemp(prefix=time.strftime('e850-boot-core-%Y%m%d-%H%M%S-'),dir=P)); dst=Path(str(folder)+'.zip')
    try:
        h=load_helper(P);files,summary=collect(h,OUT,P)
    except Exception as e:
        files={};summary={'preflight':{'status':'BLOCKED','reason':str(e)[:500]}}
    blocked=any(x['status']=='BLOCKED' for x in summary.values());marker='BOOT_CORE_INPUTS_PARTIAL' if blocked else 'BOOT_CORE_INPUTS_CAPTURED_PRIVATE'
    files['session.log']=(marker+'\n'+json.dumps(summary,sort_keys=True,indent=2)+'\nHOST_ONLY; no build, mount, install, hardware or publication\n').encode()
    mf={'kind':'PRIVATE_BOOT_CORE_INPUTS_NOT_FOR_INSTALL_OR_PUBLICATION','runtime':'NOT_RUN','independent_reproduction':'NOT_VALIDATED','sections':summary,'files':{n:ident(b) for n,b in files.items()}}
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
        z.writestr('manifest.json',json.dumps(mf,indent=2,sort_keys=True)+'\n')
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None and len(z.namelist())==len(files)+1 and all(z.read(n)==b for n,b in files.items()),'output ZIP mismatch')
    print(marker,flush=True);print('RESULT',dst,flush=True);return int(blocked)


if __name__=='__main__':sys.exit(main())

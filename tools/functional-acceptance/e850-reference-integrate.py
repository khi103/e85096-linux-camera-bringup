#!/usr/bin/env python3
"""Reference-first host integration. No RF, target writes, or boot changes."""
import hashlib, json, os, re, shutil, sys, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
REF=Path.home()/'soc-project/e85096-dvs-bringup'
PIN='ff875bb8fa31bfece6f6b1e937374761fea31170'
PATCH='modules/scsc-wifi/vendor-fixes.patch'
PATCH_BLOB='b52bac33d4efa9f0ceab3fd9780828876495d80d'
HELPER='e850-resume-wlbt-bluez-transport.py'
HELPER_SHA='49a60810f39f1a02bd4d105045997954388adfe4e928178ef316ac76df010bec'
DIRS=('drivers/misc/samsung/scsc','drivers/net/wireless/scsc')
EDIT={DIRS[0]+'/mxproc.c',DIRS[1]+'/dev.c'}
WANTED={'scsc_mx','scsc_wlan'}
CAM='drivers/media/platform/exynos/camera/'
CAMERAS={
 'ov5647':('r3-residual-ov5647-xchoe938','1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403',7640824,'b3d30f97ad790093fc2d33f013de8e1f8daa2d0e39b8518186f24e72e83596d6','afdcc656309a08215d9312aeb206e2cb2d37facfc9a36be5a36bdc9418be7992'),
 'dvs':('r3-residual-dvs-e3ow9qpc','8a882f5c661a777cfe97e3ec118815a1a86608089605b1e010c09d9d46713aa4',7643880,'b0ef1e7d2258e72ec40cbd9107673ad57a75314b15ea44a08e3e9f51261ebb17',None)}

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,digest,cap=128*1024*1024):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));v=p.read_bytes();need(sha(v)==digest,'Identity differs '+str(p));return v
def note(s):print(s,flush=True)
def git_blob(b):return hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()
def owner(o,d):
    p=Path(o);n=p.name.removesuffix('.ko').replace('-','_')
    return n if str(p.parent)==d or str(p.parent).endswith('/'+d) or str(p.parent)=='.' else None

def group_exports(rows,d,names,strict=False):
    result={n:{} for n in names}
    for symbol,(crc,o,attrs) in rows.items():
        n=owner(o,d)
        if n in names:result[n][symbol]=(crc,attrs)
        elif strict:raise RuntimeError('Unexpected export owner '+o+' '+symbol)
    return result

def compare_exports(expected,actual):
    diff={}
    for n in sorted(expected.keys()|actual.keys()):
        a=expected.get(n,{});b=actual.get(n,{})
        delta={'missing':sorted(a.keys()-b.keys()),'added':sorted(b.keys()-a.keys()),'changed':sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])}
        if any(delta.values()):diff[n]=delta
    return diff

def imports(raw,rows):
    result={}
    for l in raw.decode().splitlines():
        f=l.split();need(len(f)==2 and re.fullmatch(r'0x[0-9a-fA-F]{8}',f[0]) and f[1] not in result,'Invalid import row')
        need(f[1] in rows and rows[f[1]][0]==int(f[0],16),'Import CRC differs '+f[1]);result[f[1]]=int(f[0],16)
    need('module_layout' in result,'No module_layout');return result

def reference(b):
    patch=b.git(REF,'show',PIN+':'+PATCH)
    need(git_blob(patch)==PATCH_BLOB,'Pinned reference patch differs')
    need(set(re.findall(rb'(?m)^\+\+\+ b/(\S+)$',patch))=={n.encode() for n in EDIT},'Unexpected reference patch scope')
    return patch

def retained(b,graph,release,report):
    result={}
    cis=CAM+'sensor/module_framework/cis/is-cis-ov5647.c'
    for kind,(w,digest,size,group,poll) in CAMERAS.items():
        try:
            work=b.BASE/w;tree=work/'vendor-src';p=work/'candidate/fimc-is.ko';need(p.stat().st_size==size and b.digest(p)==digest,'Provider differs')
            checked(tree/(CAM+'is-groupmgr.c'),group)
            if poll:checked(tree/(CAM+'is-video-ssvc0.c'),poll)
            if kind=='ov5647':
                v=graph['modules']['is_cis_ov5647'];q=b.OLD/'module-root/lib/modules'/release/v['path'];need(q.is_file() and not q.is_symlink() and q.stat().st_size==v['bytes'] and b.digest(q)==v['sha256']=='19f28b780ebbdb91d8aa64bc82716ab2a1ae3068fc9f8ce1aed2c5ce47238072','Retained OV CIS differs')
                s=(tree/cis).read_text();start=s.index('static int sensor_ov5647_cis_mode_change');end=s.index('static int sensor_ov5647_cis_stream_on',start);s=s[start:end]
                need(all(t in s for t in ('0x380e, ov5647_modes[mode].vts >> 8','0x380f, ov5647_modes[mode].vts & 0xff','OV5647_MIPI_CTRL00_STREAM_OFF','OV5647_REG_FRAME_OFF_NUMBER, 0x0f','OV5647_REG_PAD_OUT, 0x01')),'VTS/LP11 not established')
            result[kind]={'status':'RETAINED_HOST_ABI_CANDIDATE_NOT_RUNTIME_PASS','module':[size,digest],'work':str(work)}
        except Exception as ex:result[kind]={'status':'HOLD','reason':str(ex)}
    for name,rel,digest in [('firmware','r3-wlbt-firmware-3zdk8gm5/wlbt-firmware-host-only.tar.gz','775450bb074237ac2577fee11a8a8143258d465a0b5ca5617e79ba273df56c7c'),('bluetooth','r3-wlbt-bluez-l00mkaz4/wlbt-bluez-lifecycle-host-only.tar.gz','13e20c5ccd7f8fa9b0f19ae08926b68a5cbd4fc5b27466e22b2678697e6a11d0')]:
        try:p=b.BASE/rel;need(p.is_file() and not p.is_symlink() and b.digest(p)==digest,'Retained archive differs');result[name]={'status':'RETAINED_NOT_FOR_ACTIVATION','sha256':digest}
        except Exception as ex:result[name]={'status':'HOLD','reason':str(ex)}
    report['retained']=result

def wlan_build(b,h,cfg,sym,graph,delta,patch,report):
    rows=h.symbols(sym);mods=graph['modules'];names={d:{n for n,v in mods.items() if Path(v['path']).parent.as_posix()=='kernel/'+d} for d in DIRS}
    need(WANTED<=set.union(*names.values()),'Expected modules absent')
    order=(b.OLD/'modules.order').read_text().splitlines()
    need(all(names[d]=={Path(n).stem.replace('-','_') for n in order if Path(n).parent.as_posix()==d} for d in DIRS),'Module order/graph differs')
    env=dict(os.environ,PATH=str(b.LLVM)+':'+os.environ['PATH'])
    for k in tuple(env):
        if k.startswith(('KBUILD_','KCONFIG_')) or k in ('MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','ARCH','CROSS_COMPILE','LLVM','LLVM_IAS'):env.pop(k,None)
    for k in ('make','git','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):need(shutil.which(k,path=env['PATH']),'Missing tool '+k)
    need('r450784e' in b.run(b.LLVM/'clang','--version',env=env).decode() and '14.0.7' in b.run(b.LLVM/'ld.lld','--version',env=env).decode(),'Toolchain identity differs')
    fields=('name','vermagic','depends','softdep','firmware','parm','signer','sig_id','sig_key','sig_hashalgo','alias')
    info=lambda p:{k:b.run('modinfo','-F',k,p,env=env).decode().strip() for k in fields}
    imp=lambda p:imports(b.run('modprobe','--dump-modversions',p,env=env),rows)
    old={}
    for n in h.closure(graph,sorted(set.union(*names.values()))):
        v=mods[n];p=b.OLD/'module-root/lib/modules'/h.REL/v['path'];need(p.is_file() and not p.is_symlink() and p.stat().st_size==v['bytes'] and b.digest(p)==v['sha256'],'Old module differs '+n)
        if n in set.union(*names.values()):old[n]=(info(p),imp(p),p)
    need(shutil.disk_usage(b.BASE).free>=12*1024**3,'Need 12GiB isolated build space')
    work=Path(tempfile.mkdtemp(prefix='r3-reference-integrated-',dir=b.BASE));tree=work/'vendor-src';out=work/'build';out.mkdir();report['work']=str(work);log=work/'build.log'
    b.git(b.S,'worktree','add','--detach',tree,b.HEAD);b.git(tree,'apply','--index','--binary','-',data=delta);need(b.git(tree,'diff','--binary','HEAD')==delta,'Baseline clone differs')
    # Only the two pinned source changes, no legacy parser or RF policy changes.
    try:b.git(tree,'apply','--check','-',data=patch)
    except RuntimeError:
        b.git(tree,'apply','--reverse','--check','-',data=patch);report['wlan']={'status':'REFERENCE_PATCH_ALREADY_PRESENT_IN_BASELINE_NO_REBUILD'};return
    b.git(tree,'apply','-',data=patch);need(set(b.git(tree,'diff','--name-only').decode().splitlines())==EDIT,'Unexpected source edits');(work/'reference.patch').write_bytes(patch)
    edited={n:b.digest(tree/n) for n in EDIT};report['source_sha256']=edited
    (out/'.config').write_bytes(cfg);cmd=['make','-C',str(tree),'O='+str(out),*b.FLAGS]
    b.build(cmd+['olddefconfig'],env,log,note);need((out/'.config').read_bytes()==cfg,'Config differs');b.build(cmd+['-j2','modules_prepare'],env,log,note)
    need((out/'.config').read_bytes()==cfg and b.digest(out/'include/config/kernel.release')==b.HASHES['include/config/kernel.release'],'Prepared ABI differs')
    validated={};report['modules']=validated
    for d in DIRS:
        ns=names[d];expected=group_exports(rows,d,ns)
        filtered=b''.join(l for l in sym.splitlines(keepends=True) if owner(l.split()[2].decode(),d) not in ns);(out/'Module.symvers').write_bytes(filtered)
        b.build(cmd+['M='+str(tree/d),'-j2','modules'],env,log,note)
        need((out/'.config').read_bytes()==cfg and (out/'Module.symvers').read_bytes()==filtered and b.digest(out/'include/config/kernel.release')==b.HASHES['include/config/kernel.release'],'Build inputs changed')
        kos={p.stem.replace('-','_'):p for p in (tree/d).glob('*.ko')};need(set(kos)==ns,'Rebuilt module set differs '+d)
        got=group_exports(h.symbols((tree/d/'Module.symvers').read_bytes()),d,ns,True);diff=compare_exports(expected,got);report['export_diff_'+Path(d).parent.name+'_'+('core' if d==DIRS[0] else 'wlan')]=diff;need(not diff,'Export ABI differs '+str(diff)[:2000])
        for n,p in kos.items():
            need(p.is_file() and not p.is_symlink(),'Unsafe module '+n);meta,oldimp,_=old[n];need(info(p)==meta and imp(p)==oldimp,'Import set/metadata differs '+n)
            elf=b.run(b.LLVM/'llvm-readelf','-h',p,env=env).decode();need('AArch64' in elf and 'REL (Relocatable file)' in elf,'ELF differs '+n)
            validated[n]={'exports':len(got[n]),'imports':len(oldimp),'status':'ABI_PASS'}
    need(b.check_baseline()==delta and all(b.digest(tree/n)==v for n,v in edited.items()),'Baseline or candidate changed')
    dest=work/'candidate';dest.mkdir();files={}
    for n in sorted(WANTED):
        d=next(d for d in DIRS if n in names[d]);p=tree/d/(n+'.ko');compact=dest/(n+'.ko');b.run(b.LLVM/'llvm-strip','--strip-debug','-o',compact,p,env=env);need(info(compact)==old[n][0] and imp(compact)==old[n][1],'Stripped ABI differs '+n);files[compact.name]=[compact.stat().st_size,b.digest(compact)]
    report['wlan']={'status':'REFERENCE_PATCH_HOST_ABI_PASS_NOT_FOR_INSTALL','files':files,'path':str(dest),'original_regdb_parser':'UNCHANGED'}
    (dest/'manifest.json').write_text(json.dumps(report['wlan'],indent=2)+'\n')

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL --run');start=time.monotonic();out=P/('e850-reference-integrate-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();report={'scope':'HOST_ONLY_NO_BOARD_OR_RF_CHANGE','status':'STOP'};rc=1
    try:
        p=P/HELPER;h=types.ModuleType('verified_helpers');h.__file__=str(p);exec(compile(checked(p,HELPER_SHA),str(p),'exec'),h.__dict__);b=h.helper(P/h.HELPER);delta=b.check_baseline();cfg,sym,g=h.evidence(h.checked(P/h.EVID,h.EVID_SHA,4*1024*1024));need((b.OLD/'.config').read_bytes()==cfg and (b.OLD/'Module.symvers').read_bytes()==sym,'Baseline evidence differs')
        retained(b,g,h.REL,report);report['retained_seconds']=round(time.monotonic()-start,2);patch=reference(b);wlan_build(b,h,cfg,sym,g,delta,patch,report);report['status']='HOST_INTEGRATION_CANDIDATES_ONLY';rc=0
    except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);note('STOP: '+str(ex))
    report['seconds']=round(time.monotonic()-start,2);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:z.write(out/'summary.json','summary.json')
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'ZIP CRC')
    note('UPLOAD: '+str(dst)+'; no installation authorized');return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

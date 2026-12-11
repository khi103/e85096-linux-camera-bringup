#!/usr/bin/env python3
"""Host-only DVS compatibility provider candidate. Keep original DVS/OV and boot artifacts.
Use the exact private comparison ZIP; never publish its vendor source or patch.
"""
import collections, hashlib, io, json, os, re, shutil, signal, subprocess, sys, tempfile, time, zipfile
from pathlib import Path, PurePosixPath

P=Path('/mnt/c/Users/Public')
OUT=Path.home()/'soc-project/linux510-out-base'
DVS=OUT/'r3-friday-prep-th2zjhwd'
SRC=DVS/'dvs-src'
OLD=OUT/'r3-regdb-6eyv3jp4/build'
LLVM=Path.home()/'soc-project/toolchains/clang-r450784e/bin'
CAM='drivers/media/platform/exynos/camera/'
HEAD='3b6b9ca5103485746684be1921bc01c0c04c8420'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
VERMAGIC=REL+' SMP preempt mod_unload modversions aarch64'
PRIOR='e850-dvs-compatibility-20261212-031133-xmm4b3w9.zip'
PRIOR_SHA='c4daf2719b029ae5fe479d359c476b1b891eb97a00f894f01fa690291e9934c1'
INNER_SHA='ec06a5f40885787871b906c2e59777251170ff1df28741b64403e0c0473963a3'
R20_PATCH='fb6ace5c3da98f01785be71454aacdf1c65418e9c341169fe0b6e2a0a9fd47c5'
BASE={'.config':'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777','Module.symvers':'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6','include/config/kernel.release':'a930537968fdc9287f887c23d1a3183aa98a86319d4e0333e2640b4b315162d3','arch/arm64/boot/Image':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'}
OLD_DVS={'dvs-variant/fimc-is.ko':'39381890e63fbc5419efa3b49ed8d328496f2a8c9ab384cd525766a9be11ce33','dvs-variant/is-cis-s5krc1s.ko':'3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a'}
FLAGS=['ARCH=arm64','LLVM=1','LLVM_IAS=1','CROSS_COMPILE=aarch64-linux-gnu-','CROSS_COMPILE_COMPAT=arm-linux-gnueabi-','CROSS_COMPILE_ARM32=arm-linux-gnueabi-','TARGET_SOC=s5e3830','KCFLAGS=-D__ANDROID_COMMON_KERNEL__']
CAP=64*1024*1024
EXPECTED={'Makefile': 'f3ccdd324d47f43cd3c59c6709a1eae1687d065701ef418ca8f049ba931dd1b4',
 'is-core.c': 'cf1c6f692e7b37d713f73f5a902a64d0f5300a1b1a67530dacf022a99bec0612',
 'is-device-csi_v4.c': '16415ffe78a1f6a6a6a6225c0e278af5bab798ea4a9303518361e817118789cc',
 'is-device-ischain.c': 'e0d3e90b5943e3fe6937818d76e379e2832566c00db2e1db5e73438a18274871',
 'is-device-sensor.h': 'fbb5f0741924068c484345bb0fd8a2bb62a78754a8a5d8a4022678139c51a28a',
 'is-device-sensor_v2.c': '746240c902a3fd3e2f294683be3d2154dacc6040b53e1373b1ff995f603ebc75',
 'is-groupmgr.c': 'e0670bf900e6f93f1a6752ed38f3f59834f9580b0e29f1202e59fabb5065a9c0',
 'is-i2c-config.c': 'd10b8143d8f26057b49e642630937e511de75708edbd5a7012fbf1c0fc186be9',
 'is-resourcemgr.c': '410098fb32e192f17d86e61b581181c960b466966d7ca9beba8ceb8c7320d6db',
 'is-subdev-ctrl.c': 'b8a515ab1600b2075891c5d2a84d3e293827553f5a1e02f0732b597e229d0eaa',
 'sensor/module_framework/is-device-sensor-peri.c': 'aa863768f1ba99325ca416200596754516a3f8a633c983c8150b67bd505bce10'}

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(p,limit=128*1024*1024):
    p=Path(p);need(p.is_file() and not p.is_symlink() and 0<=p.stat().st_size<=limit,'Missing/unsafe/oversized '+str(p))
    return p.read_bytes()
def checked(p,h,limit=128*1024*1024):
    b=regular(p,limit);need(sha(b)==h,'Hash mismatch '+str(p));return b
def run(*args,env=None,data=None,timeout=180):
    a=subprocess.run([str(x) for x in args],input=data,env=env,capture_output=True,timeout=timeout)
    need(a.returncode==0,'RC '+str(a.returncode)+' '+str(args[0])+': '+a.stderr.decode(errors='replace')[-1800:])
    need(len(a.stdout)<=CAP,'Command output too large');return a.stdout
def git(tree,*args,data=None):
    return run('git','-C',tree,*args,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),data=data,timeout=900)
def once(b,a,c):
    need(b.count(a)==1,'Source anchor differs: '+repr(a[:90]))
    return b.replace(a,c,1)
def relpath(n):
    pp=PurePosixPath(n);need(not pp.is_absolute() and str(pp)==n and all(re.fullmatch(r'[A-Za-z0-9_.+-]+',x) and x not in ('.','..') for x in pp.parts),'Unsafe path '+n)
    return n
def unzip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        items=z.infolist()
        need(len(items)<=200 and len(items)==len(set(z.namelist())) and sum(x.file_size for x in items)<=CAP and all(not x.is_dir() for x in items),'Archive inventory/size')
        need(z.testzip() is None,'Archive CRC')
        for n in z.namelist():relpath(n)
        m=json.loads(z.read('manifest.json'))
        need(set(z.namelist())==set(m['files'])|{'manifest.json'},'Manifest membership mismatch')
        files={n:z.read(n) for n in m['files']}
        need(all([len(b),sha(b)]==m['files'][n] for n,b in files.items()),'Manifest hash mismatch')
        return files,m
def evidence(raw):
    need(sha(raw)==PRIOR_SHA,'Prior result SHA differs')
    outer,m=unzip(raw);need(m['rc']==0 and m['kind']=='PRIVATE_HOST_RESULT','Previous comparison failed')
    s=outer['session.log'].decode().splitlines()
    need('ETHERNET_CANDIDATE_PACKAGE_READY_NOT_FOR_INSTALL' in s and 'DVS_SOURCE_COMPARISON_READY; no source edits or build; no board I/O' in s and not any(l.startswith('STOP:') for l in s),'Prior result markers')
    inner=outer['dvs-source-comparison.zip'];need(sha(inner)==INNER_SHA,'Comparison SHA differs')
    f,m=unzip(inner);need(m['source_head']==HEAD and m['r20_patch_sha256']==R20_PATCH and sha(f['r20-accepted.patch'])==R20_PATCH and len(f)==123,'Comparison source identity')
    return f,m
def merge(base,ov,dvs):
    # Actual three-way merge, no acceptance of conflicts.
    with tempfile.TemporaryDirectory() as t:
        p=[Path(t)/n for n in ('dvs','base','ov')]
        for q,b in zip(p,(dvs,base,ov)):q.write_bytes(b)
        return run('git','merge-file','-p',*p)
def transforms(files,m):
    out={};counts=collections.Counter()
    for n,row in m['comparison'].items():
        if n.startswith('DVS_EXTRA:'):
            need(sha(files['dvs/'+n.split(':',1)[1]])==row['sha256'],'DVS extra identity');continue
        relpath(n);base,ov,dvs=[files[k+'/'+n] for k in ('ov-index','ov-r20','dvs')]
        need([sha(b) for b in (base,ov,dvs)]==[row[k] for k in ('ov_index','ov_r20','dvs')],'Comparison row hash: '+n)
        cls='ALREADY_IDENTICAL_TO_OV_R20' if dvs==ov else 'SAME_OV_INDEX_BASE_REVIEW_COMMON_FIX' if dvs==base else 'DIVERGENT_REVIEW_DVS_SPECIFIC_CHANGES'
        need(cls==row['classification'],'Classification differs '+n);counts[cls]+=1
        if dvs==ov:continue
        if dvs==base:b=ov
        else:
            need(n in ('is-device-csi_v4.c','is-groupmgr.c','is-video-ssvc0.c'),'Unreviewed divergent source '+n)
            b=merge(base,ov,dvs)
        if b!=dvs:out[n]=b
    need(dict(counts)=={'ALREADY_IDENTICAL_TO_OV_R20':27,'SAME_OV_INDEX_BASE_REVIEW_COMMON_FIX':9,'DIVERGENT_REVIEW_DVS_SPECIFIC_CHANGES':3},'Unexpected comparison totals')
    n='is-device-sensor_v2.c'
    out[n]=once(out[n],b'if (!device || device->sensor_id != SENSOR_NAME_OV5647 ||\n\t    device->ischain)',b'if (!device || (device->sensor_id != SENSOR_NAME_OV5647 &&\n\t    device->sensor_id != SENSOR_NAME_S5KRC1S) || device->ischain)')
    n='sensor/module_framework/is-device-sensor-peri.c'
    out[n]=once(out[n],b'/* RAW OV5647 owns exposure in its CIS mode setup. No host AE ops. */\n\t\tif (e850_raw_sensor_only(device) && cis->id == SENSOR_NAME_OV5647 &&',b'/* RAW CIS mode setup owns sensor controls; no framework AE ops. */\n\t\tif (e850_raw_sensor_only(device) && cis->id == device->sensor_id &&\n\t\t    (cis->id == SENSOR_NAME_OV5647 || cis->id == SENSOR_NAME_S5KRC1S) &&')
    out[n]=once(out[n],b'minfo("E850_RAW_CIS_EXPOSURE_OWNED; framework AE not supported\\n", device);',b'if (cis->id == SENSOR_NAME_S5KRC1S)\n\t\t\t\tminfo("E850_DVS_CIS_MODE_OWNED; framework AE not supported\\n", device);\n\t\t\telse\n\t\t\t\tminfo("E850_RAW_CIS_EXPOSURE_OWNED; framework AE not supported\\n", device);')
    n='is-groupmgr.c'
    out[n]=once(out[n],b'if (sensor->ischain)\t/* e850 bypass: untagged VC0 frames never clear it */',b'if (sensor->ischain || e850_raw_sensor_only(sensor))')
    need({n:sha(b) for n,b in out.items()}==EXPECTED,'Reviewed output source identities differ')
    csi=out['is-device-csi_v4.c']
    for v in (b'static uint e850_csi_crc_keep;',b'static uint e850_csi_err_stop = CSI_ERR_COUNT;',b'static uint e850_csi_speed;',b'static uint e850_csi_settle;'):
        need(csi.count(v)==1,'DVS CSI default changed')
    return out
def verify_live(tree,files):
    for n,b in files.items():
        if n.startswith('dvs/'):
            p=tree/(CAM+n[4:]);need(p.resolve()==tree.resolve()/(CAM+n[4:]) and regular(p,2*1024*1024)==b,'Actual DVS source differs '+n)
def config(raw):
    a={}
    for line in raw.decode().splitlines():
        if line.startswith('CONFIG_') and '=' in line:
            k,v=line.split('=',1);need(k not in a,'Duplicate config '+k);a[k]=v
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):
            k=line[2:-11];need(k not in a,'Duplicate config '+k);a[k]='n'
    return a
def check_config(original,candidate):
    a,b=config(original),config(candidate)
    k='CONFIG_CAMERA_CIS_S5KRC1S_OBJ'
    need(a.get(k,'n')=='n' and b.get(k)=='m','DVS config selection differs')
    diff={x:(a.get(x,'n'),b.get(x,'n')) for x in a.keys()|b.keys() if a.get(x,'n')!=b.get(x,'n')}
    need(diff=={k:('n','m')},'Unexpected config changes: '+repr(diff)[:1500])
def symbols(raw):
    d={}
    for l in raw.decode().splitlines():
        a=l.split()
        need(len(a) in (4,5) and re.fullmatch('0x[0-9a-fA-F]{8}',a[0]) and a[1] not in d,'Malformed/duplicate symbol')
        d[a[1]]=(int(a[0],16),a[2],tuple(a[3:]))
    return d
def provider_owner(p):return p.endswith('/fimc-is') or p=='fimc-is'
def split_symvers(raw):
    rows=symbols(raw);old={k:(v[0],v[2]) for k,v in rows.items() if provider_owner(v[1])}
    need(len(old)==52,'Original provider export count differs')
    filtered=b''.join(l for l in raw.splitlines(keepends=True) if not provider_owner(l.split()[2].decode()))
    return rows,old,filtered
def check_exports(raw,old):
    a=symbols(raw)
    need(all(provider_owner(v[1]) for v in a.values()) and {k:(v[0],v[2]) for k,v in a.items()}==old,'Rebuilt export ABI differs')
    return a
def imports(raw):
    d={}
    for l in raw.decode().splitlines():
        a=l.split();need(len(a)==2 and re.fullmatch(r'0x[0-9a-fA-F]+',a[0]) and a[1] not in d,'Invalid import CRC row')
        d[a[1]]=int(a[0],16)
    need('module_layout' in d,'Missing module_layout')
    return d
def verify_imports(d,rows,count):
    need(len(d)==count and all(k in rows and rows[k][0]==v for k,v in d.items()),'Import CRC/owner mismatch')
def build(cmd,env,log,note):
    note('BUILD '+repr([str(x) for x in cmd]))
    with log.open('ab') as f:
        p=subprocess.Popen([str(x) for x in cmd],stdout=f,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        try:rc=p.wait(timeout=3600)
        finally:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=15)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
    note('BUILD_RC='+str(rc));need(rc==0,'Build failure '+str(log))
def source_snapshot(tree):
    need(git(tree,'rev-parse','HEAD').decode().strip()==HEAD,'DVS HEAD changed')
    d=git(tree,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')
    need(d,'Empty DVS source delta')
    ls=git(tree,'ls-files','--others','--exclude-standard','-z').decode().split('\0');need(ls[-1]=='','Invalid untracked paths')
    extras={}
    for n in ls[:-1]:
        relpath(n)
        need(n.startswith((CAM,'arch/arm64/boot/dts/','include/dt-bindings/camera/')) and n.endswith(('.c','.h','.dts','.dtsi')),'Unreviewed untracked DVS source: '+n)
        p=tree/n;need(p.resolve()==tree.resolve()/n,'Redirected untracked file')
        extras[n]=regular(p,2*1024*1024)
    need(len(extras)<=100 and sum(map(len,extras.values()))<=CAP,'Untracked source limit')
    return d,extras
def baseline():
    for n,h in BASE.items():checked(OLD/n,h)
    for n,h in OLD_DVS.items():checked(DVS/n,h)
def main():
    if len(sys.argv)!=1:raise SystemExit('Usage: python3 -I e850-build-dvs-compatible.py')
    need(os.geteuid()!=0,'Use ordinary WSL user, not sudo')
    fd,logpath=tempfile.mkstemp(prefix='e850-dvs-compatible-build-'+time.strftime('%Y%m%d-%H%M%S')+'-',suffix='.log',dir=P)
    with os.fdopen(fd,'w',encoding='utf-8',buffering=1) as f:
        def note(s):print(s,flush=True);print(s,file=f,flush=True)
        try:
            files,manifest=evidence(checked(P/PRIOR,PRIOR_SHA));outfiles=transforms(files,manifest)
            verify_live(SRC,files);baseline();note('DVS_SOURCE_AND_REVIEWED_MERGE_PASS')
            env=dict(os.environ,PATH=str(LLVM)+':'+os.environ['PATH'])
            for k in tuple(env):
                if k.startswith(('KBUILD_','KCONFIG_')) or k in ('MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','ARCH','CROSS_COMPILE','LLVM','LLVM_IAS'):env.pop(k,None)
            for k in ('make','git','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):need(shutil.which(k,path=env['PATH']) is not None,'Missing tool '+k)
            need('r450784e' in run(LLVM/'clang','--version',env=env).decode() and '14.0.7' in run(LLVM/'ld.lld','--version',env=env).decode(),'Toolchain identity mismatch')
            need(shutil.disk_usage(OUT).free>=12*1024**3,'Need 12 GiB for isolated camera worktree/build')
            basecfg=checked(OLD/'.config',BASE['.config']);basesym=checked(OLD/'Module.symvers',BASE['Module.symvers'])
            rows,ex,filtered=split_symvers(basesym)
            oldko=DVS/'dvs-variant/fimc-is.ko';cis=DVS/'dvs-variant/is-cis-s5krc1s.ko'
            def info(p,k):return run('modinfo','-F',k,p,env=env).decode().strip()
            def imp(p):return imports(run('modprobe','--dump-modversions',p,env=env))
            oldimp=imp(oldko);cisimp=imp(cis)
            verify_imports(oldimp,rows,309);verify_imports(cisimp,rows,24)
            need(info(oldko,'name')=='fimc_is' and info(cis,'name')=='is_cis_s5krc1s' and info(oldko,'vermagic')==info(cis,'vermagic')==VERMAGIC,'Old DVS module metadata')
            delta,extras=source_snapshot(SRC)
            work=Path(tempfile.mkdtemp(prefix='r3-dvs-compatible-',dir=OUT));tree=work/'vendor-src';out=work/'build';out.mkdir();lf=work/'build.log'
            note('WORK '+str(work));git(SRC,'worktree','add','--detach',str(tree),HEAD);git(tree,'apply','--index','--binary','-',data=delta)
            for n,b in extras.items():
                dst=tree/n;need(not dst.exists() and not dst.is_symlink(),'Untracked clone path exists '+n);dst.parent.mkdir(parents=True,exist_ok=True)
                with dst.open('xb') as t:t.write(b)
            need(source_snapshot(tree)==(delta,extras),'DVS clone snapshot mismatch')
            verify_live(tree,files)
            # Change only reviewed camera files; DVS-specific CIS, DTS, and other source unchanged.
            for n,b in outfiles.items():
                dst=tree/(CAM+n);need(regular(dst)==files['dvs/'+n],'Clone source changed '+n)
                dst.write_bytes(b);need(regular(dst)==b,'Source writeback differs '+n);note('SOURCE '+n+' '+sha(b))
            mod=tree/CAM
            need((mod/'Makefile').read_bytes()==outfiles['Makefile'],'Scoped Kbuild mismatch')
            newdelta,newextras=source_snapshot(tree);need(newextras==extras,'New untracked source changed')
            (work/'candidate-source.patch').write_bytes(newdelta)
            (out/'.config').write_bytes(basecfg)
            # Use the existing vendor configuration selection tool, not an ad hoc unrelated config.
            run(tree/'scripts/config','--file',out/'.config','--module','CAMERA_CIS_S5KRC1S_OBJ',env=env)
            cmd=['make','-C',str(tree),'O='+str(out),*FLAGS]
            build(cmd+['olddefconfig'],env,lf,note);check_config(basecfg,(out/'.config').read_bytes());note('DVS_ONLY_CONFIG_CHANGE_PASS')
            build(cmd+['-j2','modules_prepare'],env,lf,note);check_config(basecfg,(out/'.config').read_bytes())
            checked(out/'include/config/kernel.release',BASE['include/config/kernel.release'])
            (out/'Module.symvers').write_bytes(filtered)
            build(cmd+['M='+str(mod),'-j2','modules'],env,lf,note)
            check_config(basecfg,(out/'.config').read_bytes());checked(out/'include/config/kernel.release',BASE['include/config/kernel.release'])
            need((out/'Module.symvers').read_bytes()==filtered,'Baseline symbol input changed')
            ko=mod/'fimc-is.ko';need(ko.is_file() and not ko.is_symlink(),'No camera provider output')
            newex=check_exports(regular(mod/'Module.symvers'),ex)
            union=dict(rows);union.update(newex)
            newimp=imp(ko);verify_imports(newimp,union,309);need(newimp==oldimp,'Provider import set differs')
            verify_imports(cisimp,union,24)
            # Retain previously built CIS. Check exact metadata of the new provider.
            for k in ('name','vermagic','depends','softdep','firmware','signer','sig_id','sig_key','sig_hashalgo'):
                need(info(oldko,k)==info(ko,k),'Provider metadata differs '+k)
            need(not info(ko,'signer'),'Signed module cannot be stripped')
            need('AArch64' in run(LLVM/'llvm-readelf','-h',ko,env=env).decode(),'Wrong ELF architecture')
            for k in ('e850_csi_crc_keep','e850_csi_err_stop','e850_csi_speed','e850_csi_settle','e850_csi_crc_count'):
                need(k+':' in info(ko,'parm'),'DVS parameter missing: '+k)
            dest=work/'candidate';dest.mkdir()
            full=dest/'fimc-is.full.ko';shutil.copyfile(ko,full)
            compact=dest/'fimc-is.ko';run(LLVM/'llvm-strip','--strip-debug','-o',compact,full,env=env)
            need(imp(compact)==newimp and all(info(compact,k)==info(full,k) for k in ('name','vermagic','depends','softdep','firmware','parm','signer','sig_id','sig_key','sig_hashalgo')),'Compact module ABI differs')
            # Existing sensor module bytes retained, no recompilation.
            cisdest=dest/'is-cis-s5krc1s.ko';cisdest.write_bytes(checked(cis,OLD_DVS['dvs-variant/is-cis-s5krc1s.ko']))
            need(sha(regular(cisdest))==OLD_DVS['dvs-variant/is-cis-s5krc1s.ko'],'CIS copy differs')
            need(source_snapshot(SRC)==(delta,extras),'Original DVS source changed')
            need(source_snapshot(tree)==(newdelta,newextras),'Candidate source changed during build')
            for n,b in outfiles.items():need(regular(tree/(CAM+n))==b,'Candidate modified during build '+n)
            baseline()
            ready={'kind':'HOST_ONLY_NOT_FOR_INSTALL','release':REL,'source_sha256':EXPECTED,'patch_sha256':sha(newdelta),'provider_exports':52,'provider_imports':309,'cis_imports':24,'files':{p.name:[p.stat().st_size,sha(regular(p))] for p in (full,compact,cisdest)},'dvs_transport':'RAW8, existing sensor-specific settings retained','runtime':'NOT_RUN','crc_policy':'strict defaults; do not enable crc_keep or err_stop=0'}
            (dest/'ready.json').write_text(json.dumps(ready,indent=2,sort_keys=True)+'\n')
            note('DVS_CANDIDATE '+str(dest)+' '+json.dumps(ready,sort_keys=True));note('DVS_COMPATIBLE_PROVIDER_HOST_BUILD_ABI_PASS; HOST_ONLY_NOT_FOR_INSTALL; no board I/O')
            rc=0
        except Exception as e:
            if 'lf' in locals() and lf.is_file():
                with lf.open('rb') as t:t.seek(max(0,lf.stat().st_size-12000));note('BUILD_LOG_TAIL\n'+t.read().decode(errors='replace'))
            note('STOP: '+str(e));rc=1
        note('RESULT '+logpath)
        return rc
if __name__=='__main__':sys.exit(main())

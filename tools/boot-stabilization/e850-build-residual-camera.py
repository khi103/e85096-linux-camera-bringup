#!/usr/bin/env python3
"""Host-only: two scoped camera-provider builds, retaining verified working artifacts.
Correct poll mask and route ISP dynamic DVFS only to the applicable path.
No clock/voltage changes, boot/install, target I/O, or changes to old trees.
"""
import binascii, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); OUT=Path.home()/'soc-project/linux510-out-base'
PRIOR='e850-residual-stabilization-20261212-142926-yse98dlr.zip'
PRIOR_SHA='98c6568e43a6d5c17a714329ab9dadce6cb0f417be0440f5af207d19a788a584'
HELPERS={'e850-build-dvs-compatible.py':'a0921a24eefd0d031e0f4da250238194510bbc21032851ca9bae0638c2d1ecba','e850-residual-stabilization.py':'f9ee03b653f3d2856dd7ff5e8d3fd90d0d2f6c4f9d36edfc9b2adfc5d5593353'}
CAM='drivers/media/platform/exynos/camera/'; REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
OV=OUT/'r3-camera-lifecycle-g9dbmzzy'; DVS=OUT/'r3-dvs-compatible-oneahpgc'
BASE=OUT/'r3-regdb-6eyv3jp4'; BASE_DIFF='60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'
VARIANTS={
 'ov5647':{'work':OV,'old':OV/'raw-exposure-candidate','compact':'cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f','full':'c70ae0a455b7b0578cf9999d6d7a2bf35cc416405e51faacd35d8c855cb6d933','group':'774c6d7ffc5a396d389313cd6c56ed11be2f28e43b09689aee5d528151b90b84','sensor':'a142fa83a26e534fdc7dda9fa8599cac19b1b27b177e417552e73b58f5df571f','dt':[161460,'d4f762d8494c1f65bce0f64903f3768622eddfcba08662fa7848ff731adf655c','f1456b16'],'patch':'fb6ace5c3da98f01785be71454aacdf1c65418e9c341169fe0b6e2a0a9fd47c5'},
 'dvs':{'work':DVS,'old':DVS/'candidate','compact':'d914f0b7815f1925fb9f7c10b61210c5a0b3b0e4f104a73f37a13288d6985df4','full':'ab7af9d838150f552c29dfac9a38c364c573035a32c89b2820ecfb5e866600a1','group':'e0670bf900e6f93f1a6752ed38f3f59834f9580b0e29f1202e59fabb5065a9c0','sensor':'746240c902a3fd3e2f294683be3d2154dacc6040b53e1373b1ff995f603ebc75','dt':[160926,'8e0037da7d32b8a08acd5c73551e3113921819e2fea5d19041a4bdee6b8023ac','b62a94c9'],'patch':'c2d1f264315ac2aab3b83d46810164e88495feac28db2f4c881494f33064d008'}}
CIS_DVS='3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a'
CIS_OV='19f28b780ebbdb91d8aa64bc82716ab2a1ae3068fc9f8ce1aed2c5ce47238072'
# Keep dual-mode bookkeeping and all real ISP DVFS handling. The pre-existing
# RAW topology predicate proves a sensor-only group with no real ISP chain.
# Do not claim this adds a RAW bandwidth request or changes domain governors.
ANCHOR=b'\tif ((!is_pm_qos_request_active(&device->user_qos)) && (sysfs_debug.en_dvfs)) {\n\t\tint scenario_id;\n\n\t\t/* try to find dynamic scenario to apply */'
CHANGE=b'''\t/* The sensor-only RAW bypass has no ISP chain to select a scenario for.
\t * Keep the real ISP policy, user QoS and domain governors unchanged.
\t */
\tif (!(device->sensor && group == &device->sensor->group_sensor &&
\t      !test_bit(IS_SENSOR_STAND_ALONE, &device->sensor->state) &&
\t      e850_raw_sensor_only(device->sensor)) &&
\t    (!is_pm_qos_request_active(&device->user_qos)) && (sysfs_debug.en_dvfs)) {
\t\tint scenario_id;

\t\t/* try to find dynamic scenario to apply */'''

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,cap=128*1024*1024):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=cap,'Missing/unsafe input '+str(p));return p.read_bytes()
def checked(p,h,cap=128*1024*1024):
    b=read(p,cap);need(sha(b)==h,'Identity differs '+str(p));return b
def helper(name,root=P):
    p=root/name;b=checked(p,HELPERS[name],1024*1024);m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m

def prior(raw,d):
    need(sha(raw)==PRIOR_SHA,'Residual result identity differs')
    f,m=d.unzip(raw);need(m['rc']==0 and m['kind']=='PRIVATE_HOST_RESULT' and m['runtime']=='NOT_RUN' and len(f)==29,'Residual manifest differs')
    log=f['session.log'].decode().splitlines()
    need('BOTH_DT_INACTIVE_SENSOR_PORTS_ONLY_DELTA_PASS; NOT_FOR_BOOT_OR_INSTALL' in log and 'OV_POLL_MASK_SOURCE_CANDIDATE_READY; DVS_ALREADY_FIXED; no build' in log and 'RESIDUAL_HOST_CANDIDATES_READY_NOT_FOR_INSTALL; no build or board I/O' in log and not any(x.startswith('STOP:') for x in log),'Prior result not established')
    for k,v in VARIANTS.items():
        b=f[k+'-inactive-ports-candidate.dtb'];need([len(b),sha(b),'%08x'%(binascii.crc32(b)&0xffffffff)]==v['dt'],'DT candidate differs '+k)
    return f

def group_fix(b,kind):
    need(sha(b)==VARIANTS[kind]['group'],'Group source differs '+kind)
    need(b.count(ANCHOR)==1 and b.count(b'is_dvfs_sel_dynamic(device, group, frame)')==1,'Dynamic policy anchor differs')
    new=b.replace(ANCHOR,CHANGE,1);need(new.replace(CHANGE,ANCHOR,1)==b,'Group delta differs');return new

def review(d,r,priorfiles,comparison):
    f,m=comparison;merged=d.transforms(f,m)
    result={}
    for kind in VARIANTS:
        src={n[7:]:b for n,b in f.items() if n.startswith('ov-r20/')} if kind=='ov5647' else {n[4:]:b for n,b in f.items() if n.startswith('dvs/')}
        if kind=='dvs':src.update(merged)
        v=VARIANTS[kind];need(sha(src['is-device-sensor_v2.c'])==v['sensor'],'RAW topology differs '+kind)
        need(src['is-device-sensor_v2.c'].count(b'bool e850_raw_sensor_only(struct is_device_sensor *device)')==1,'RAW predicate missing')
        changes={'is-groupmgr.c':group_fix(src['is-groupmgr.c'],kind)}
        if kind=='ov5647':
            changes['is-video-ssvc0.c']=r.poll_candidate(src['is-video-ssvc0.c'],f['dvs/is-video-ssvc0.c'])
            # Actual prior generated diff is the same reviewed semantic change.
            import difflib
            patch=''.join(difflib.unified_diff(src['is-video-ssvc0.c'].decode().splitlines(True),changes['is-video-ssvc0.c'].decode().splitlines(True),fromfile='a/'+CAM+'is-video-ssvc0.c',tofile='b/'+CAM+'is-video-ssvc0.c')).encode()
            need(patch==priorfiles['private-ov-poll-candidate.patch'],'Poll patch identity differs')
        else:need(sha(src['is-video-ssvc0.c'])==r.POLL_DVS,'DVS poll no longer fixed')
        result[kind]=(src,changes)
    return result

def verify_sources(tree,src):
    for n,b in src.items():
        p=tree/(CAM+n);need(p.resolve()==tree.resolve()/(CAM+n) and read(p,2*1024*1024)==b,'Retained reviewed source differs '+n)

def source_state(d,k,src):
    v=VARIANTS[k];tree=v['work']/'vendor-src';old=v['old'];checked(old/'fimc-is.ko',v['compact']);checked(old/'fimc-is.full.ko',v['full'])
    if k=='ov5647':
        checked(old/'raw-exposure.patch',v['patch']);need(sha(d.git(tree,'diff','--binary'))==v['patch'] and sha(d.git(tree,'diff','--cached','--binary','HEAD'))==BASE_DIFF,'OV accepted source delta differs')
    else:checked(v['work']/'candidate-source.patch',v['patch'])
    delta,extras=d.source_snapshot(tree)
    if k=='dvs':
        need(sha(delta)==v['patch'],'DVS accepted source delta differs')
        _,oldextras=d.source_snapshot(d.SRC);need(extras==oldextras,'DVS untracked source closure differs')
    else:need(not extras,'Unexpected OV untracked sources')
    verify_sources(tree,src)
    return delta,extras

def make_env(d):
    env=dict(os.environ,PATH=str(d.LLVM)+':'+os.environ['PATH'])
    for k in tuple(env):
        if k.startswith(('KBUILD_','KCONFIG_')) or k in ('MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','ARCH','CROSS_COMPILE','LLVM','LLVM_IAS'):env.pop(k,None)
    for k in ('make','git','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):need(shutil.which(k,path=env['PATH']) is not None,'Missing tool '+k)
    need('r450784e' in d.run(d.LLVM/'clang','--version',env=env).decode() and '14.0.7' in d.run(d.LLVM/'ld.lld','--version',env=env).decode(),'Toolchain differs')
    return env

def info(d,env,p,k):return d.run('modinfo','-F',k,p,env=env).decode().strip()
def imp(d,env,p):return d.imports(d.run('modprobe','--dump-modversions',p,env=env))
def check_cfg(d,k,basecfg,raw):
    if k=='dvs':d.check_config(basecfg,raw)
    else:need(raw==basecfg,'OV kernel config changed')

def build_one(d,k,src,changes,state,basecfg,basesym,env,note):
    v=VARIANTS[k];source=v['work']/'vendor-src';old=v['old'];delta,extras=state
    need(shutil.disk_usage(OUT).free>=12*1024**3,'Need 12 GiB free for the next isolated provider build')
    rows,ex,filtered=d.split_symvers(basesym);oldko=old/'fimc-is.ko';oldimp=imp(d,env,oldko);d.verify_imports(oldimp,rows,309)
    need(info(d,env,oldko,'name')=='fimc_is' and info(d,env,oldko,'vermagic')==d.VERMAGIC and not info(d,env,oldko,'signer'),'Accepted provider metadata differs')
    cis=None
    if k=='dvs':
        cis=old/'is-cis-s5krc1s.ko';checked(cis,CIS_DVS);d.verify_imports(imp(d,env,cis),rows,24)
    else:
        rel=Path(CAM)/'sensor/module_framework/cis/is-cis-ov5647.ko'
        opts=[d.OLD/rel,d.DVS/'module-root/lib/modules'/REL/'kernel'/rel]
        for q in opts:
            if q.is_file() and not q.is_symlink() and sha(read(q))==CIS_OV:cis=q;break
        # Exact unchanged provider exports and prior OV CIS acceptance remain the
        # required proof. Do not substitute a different CIS if local copy absent.
        if cis is None:note('OV_CIS_LOCAL_COPY_NOT_FOUND; retain existing verified installed CIS, no new CIS supplied')
        else:
            ci=imp(d,env,cis);d.verify_imports(ci,rows,len(ci));note('OV_CIS_IMPORT_CRC_PASS '+str(len(ci)))
    work=Path(tempfile.mkdtemp(prefix='r3-residual-'+k+'-',dir=OUT));tree=work/'vendor-src';out=work/'build';out.mkdir();log=work/'build.log'
    note('WORK '+k+' '+str(work))
    try:
        d.git(source,'worktree','add','--detach',str(tree),d.HEAD);d.git(tree,'apply','--index','--binary','-',data=delta)
        for n,b in extras.items():
            p=tree/n;need(not p.exists() and not p.is_symlink(),'Untracked clone path exists '+n);p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(b)
        need(d.source_snapshot(tree)==state,'Source clone differs');verify_sources(tree,src)
        mod=tree/CAM
        for n,b in changes.items():
            p=mod/n;need(read(p)==src[n],'Edit anchor changed '+n);p.write_bytes(b);note('SOURCE '+k+' '+n+' '+sha(b))
        newstate=d.source_snapshot(tree);need(newstate[1]==extras,'Candidate untracked sources changed');(work/'candidate-source.patch').write_bytes(newstate[0])
        (out/'.config').write_bytes(basecfg)
        if k=='dvs':d.run(tree/'scripts/config','--file',out/'.config','--module','CAMERA_CIS_S5KRC1S_OBJ',env=env)
        cmd=['make','-C',str(tree),'O='+str(out),*d.FLAGS]
        d.build(cmd+['olddefconfig'],env,log,note);check_cfg(d,k,basecfg,(out/'.config').read_bytes())
        d.build(cmd+['-j2','modules_prepare'],env,log,note);check_cfg(d,k,basecfg,(out/'.config').read_bytes());checked(out/'include/config/kernel.release',d.BASE['include/config/kernel.release'])
        (out/'Module.symvers').write_bytes(filtered)
        d.build(cmd+['M='+str(mod),'-j2','modules'],env,log,note)
        check_cfg(d,k,basecfg,(out/'.config').read_bytes());checked(out/'include/config/kernel.release',d.BASE['include/config/kernel.release']);need((out/'Module.symvers').read_bytes()==filtered,'Symbol input changed')
        ko=mod/'fimc-is.ko';need(ko.is_file() and not ko.is_symlink(),'Provider not built')
        newex=d.check_exports(read(mod/'Module.symvers'),ex);union=dict(rows);union.update(newex)
        newimp=imp(d,env,ko);d.verify_imports(newimp,union,309);need(newimp==oldimp,'Provider import set changed')
        if cis is not None:
            ci=imp(d,env,cis);d.verify_imports(ci,union,24 if k=='dvs' else len(ci))
        fields=('name','vermagic','depends','softdep','firmware','parm','signer','sig_id','sig_key','sig_hashalgo')
        need(all(info(d,env,oldko,x)==info(d,env,ko,x) for x in fields),'Provider metadata differs')
        eh=d.run(d.LLVM/'llvm-readelf','-h',ko,env=env).decode();need('AArch64' in eh and 'REL (Relocatable file)' in eh,'Wrong ELF architecture/type')
        dest=work/'candidate';dest.mkdir();full=dest/'fimc-is.full.ko';compact=dest/'fimc-is.ko';shutil.copyfile(ko,full);d.run(d.LLVM/'llvm-strip','--strip-debug','-o',compact,full,env=env)
        need(imp(d,env,compact)==newimp and all(info(d,env,compact,x)==info(d,env,full,x) for x in fields),'Compact ABI differs')
        need(d.source_snapshot(tree)==newstate,'Candidate sources changed during build');verify_sources(tree,dict(src,**changes));need(source_state(d,k,src)==state,'Original source changed')
        mf={'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','release':REL,'work':str(work),'provider_exports':52,'provider_imports':309,'source_patch_sha256':sha(newstate[0]),'source_sha256':{n:sha(b) for n,b in changes.items()},'files':{p.name:[p.stat().st_size,sha(read(p))] for p in (full,compact)}}
        (dest/'ready.json').write_text(json.dumps(mf,sort_keys=True,indent=2)+'\n');note('CAMERA_RESIDUAL_PROVIDER_HOST_ABI_PASS '+k+' '+json.dumps(mf,sort_keys=True));return dest,mf
    except Exception:
        if log.is_file():
            with log.open('rb') as f:f.seek(max(0,log.stat().st_size-12000));note('BUILD_LOG_TAIL '+k+'\n'+f.read().decode(errors='replace'))
        raise

def main():
    need(len(sys.argv)==1 and os.geteuid()!=0,'Use ordinary WSL: python3 -I e850-build-residual-camera.py')
    fd,logpath=tempfile.mkstemp(prefix='e850-residual-camera-build-'+time.strftime('%Y%m%d-%H%M%S')+'-',suffix='.log',dir=P)
    with os.fdopen(fd,'w',encoding='utf-8',buffering=1) as f:
        def note(s):print(s,flush=True);print(s,file=f,flush=True)
        try:
            d=helper('e850-build-dvs-compatible.py');r=helper('e850-residual-stabilization.py')
            priorfiles=prior(checked(P/PRIOR,PRIOR_SHA),d);comparison=d.evidence(checked(P/d.PRIOR,d.PRIOR_SHA));reviewed=review(d,r,priorfiles,comparison)
            d.baseline();basecfg=checked(d.OLD/'.config',d.BASE['.config']);basesym=checked(d.OLD/'Module.symvers',d.BASE['Module.symvers']);states={k:source_state(d,k,v[0]) for k,v in reviewed.items()};env=make_env(d);note('ACTUAL_RETAINED_SOURCE_AND_DT_CANDIDATES_PASS')
            # Prevalidate both variants before creating either new candidate.
            out={};payload={}
            for k in ('ov5647','dvs'):
                dest,mf=build_one(d,k,*reviewed[k],states[k],basecfg,basesym,env,note);out[k]=mf
                payload[k+'/fimc-is.ko']=read(dest/'fimc-is.ko');payload[k+'/camera.dtb']=priorfiles[k+'-inactive-ports-candidate.dtb']
            payload['dvs/is-cis-s5krc1s.ko']=checked(VARIANTS['dvs']['old']/'is-cis-s5krc1s.ko',CIS_DVS)
            d.baseline()
            # Package only new variants, not previous default files/authorization.
            dst=P/(Path(logpath).stem+'-host-only.zip');r.archive(dst,payload,{'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','variants':out,'raw_dvfs':'ISP route corrected; RAW bandwidth/thermal/CSI functional acceptance pending','saved_profile':'unchanged'})
            note('RESIDUAL_CAMERA_BOTH_HOST_ABI_PASS '+str(dst)+' SHA256='+sha(read(dst)));note('HOST_ONLY_COMPLETE; no board I/O, install, boot, frequency or voltage change');rc=0
        except Exception as e:note('STOP: '+str(e));rc=1
        note('RESULT '+logpath);return rc
if __name__=='__main__':sys.exit(main())

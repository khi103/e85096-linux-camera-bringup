#!/usr/bin/env python3
"""R20: dispatch only supported exposure controls for sensor-only OV5647. Host-only incremental build; no board I/O."""
import hashlib,io,json,os,re,shutil,sys,time,types,zipfile,tarfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
W=Path.home()/'soc-project/linux510-out-base/r3-camera-lifecycle-g9dbmzzy'
CAM=Path('drivers/media/platform/exynos/camera')
PERI='sensor/module_framework/is-device-sensor-peri.c'
SENSOR='is-device-sensor_v2.c'
CIS='sensor/module_framework/cis/is-cis-ov5647.c'
PERI_SHA='464eb198518fea69fc6be3ef9161453633718c015f7110df0c295b743cf6c221'
CIS_SHA='bfaa0ad1b8abe2454415a0e7564f9d30c21231c50050683912e28da007e90753'
CIS_KO_SHA='19f28b780ebbdb91d8aa64bc82716ab2a1ae3068fc9f8ce1aed2c5ce47238072'
ARCH='e850-r3-integration-20261209-134150-bf2663.zip'
ARCH_SHA='104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9'
CLOSURE='e850-camera-lifecycle-source-20261210-151509-u3ujjxsh.zip'
CLOSURE_SHA='9e8e311dcca2644ca563aee5f535476252c9dd5168ca20e0a9a486a35ef31952'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
ZIP='e850-display-camera-resume-20261212-001723-08082a.zip'
ZIP_SHA='9e31db8e0556031797a1b083626f854adeaf6564819f67696b9c8be0b5794ca0'
OLDLOG='e850-camera-pm-build-20261211-235345-0df857.log'
OLDLOG_SHA='b36493cf81cdea157f692c131878e9a21000aac15ea01867aafd117279c03985'
OLDKO='d623419cdcc715d44a840b6e507bd8c9dd18a44ca46787b9690ba2e3f1ef518e'
OLDFULL='ca4ccd696fdba284f63cc0cccb1db28205af40dc58a80947c9843e8ad5972741'
OLDPATCH='c8e85f356b9b599da682d61e584a161e3c3ff4e945728730acd59e34994f45f8'
SENSOR_SHA='a142fa83a26e534fdc7dda9fa8599cac19b1b27b177e417552e73b58f5df571f'
PREP='e850-camera-pm-prepared-20261211-235429-fb1e9b.tar.gz'
PREP_SHA='7b6469cf07a2b42bae913ef729a3d245419bbda173a108df218d46742cdf2d62'
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<128*1024*1024,'Missing/invalid '+str(p))
    b=p.read_bytes();need(sha(b)==h,'Hash mismatch '+str(p));return b
def load(p,h):
    p=Path(p);m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,h),str(p),'exec'),m.__dict__);return m
def once(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+repr(a[:100]));return s.replace(a,b,1)
# Exact RAW topology, invalid count and absent framework control ops only.
ANCHOR='\t\t/* set mode_change or initial exp/gain and stats */\n\t\tis_sensor_setting_mode_change(sensor_peri);'
REPLACEMENT='\t\t/* RAW OV5647 owns exposure in its CIS mode setup. No host AE ops. */\n\t\tif (e850_raw_sensor_only(device) && cis->id == SENSOR_NAME_OV5647 &&\n\t\t    cis == &sensor_peri->cis && cis->cis_ops &&\n\t\t    cis->exp_gain_cnt == EXPOSURE_GAIN_COUNT_INVALID &&\n\t\t    cis->cis_ops->cis_mode_change && cis->cis_ops->cis_stream_on &&\n\t\t    !cis->cis_ops->cis_adjust_frame_duration &&\n\t\t    !cis->cis_ops->cis_set_frame_duration &&\n\t\t    !cis->cis_ops->cis_set_exposure_time &&\n\t\t    !cis->cis_ops->cis_set_analog_gain &&\n\t\t    !cis->cis_ops->cis_set_digital_gain) {\n\t\t\tminfo("E850_RAW_CIS_EXPOSURE_OWNED; framework AE not supported\\n", device);\n\t\t} else {\n\t\t\tis_sensor_setting_mode_change(sensor_peri);\n\t\t}'

def evidence(raw):
    need(sha(raw)==ZIP_SHA,'Actual result ZIP differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and set(z.namelist())=={'session.log','target-result.zip'},'Outer inventory differs');inner=z.read('target-result.zip')
    need(sha(inner)=='689eb6cf7ba3e699b2d727edc46d5b82222e25c414cfcacaa294b8fddec7a2e3','Inner hash differs')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        need(z.testzip() is None,'Inner CRC');r=json.loads(z.read('result.json'))
        need(r['boot_id']=='6499ebed-5209-4318-83a4-b551e1cb0035' and r['runtime_rc']==1 and set(r['records'])=={'cycle0.json','kernel.kmsg','runtime.log'} and set(z.namelist())==set(r['records'])|{'result.json'},'Result differs')
        for n,v in r['records'].items():
            b=z.read(n);need([len(b),sha(b)]==v,'Record differs '+n)
        k=z.read('kernel.kmsg');t=z.read('runtime.log').decode();c=json.loads(z.read('cycle0.json'))
    rows={int(m[1]):m[2] for m in re.finditer(rb'(?m)^\d+,(\d+),\d+,[^;\n]*;([^\n]*)',k)}
    need(list(rows)==list(range(1927)),'Kernel record range differs')
    for n,msg in [(1870,b'dvfs table is NOT selected'),(1880,b'invalid exp_gain_count(0)'),(1881,b'sensor_ov5647_cis_stream_on: stream on'),(1904,b'sensor_ov5647_cis_stream_off: stream off'),(1922,b'is_sensor_runtime_suspend():0'),(1926,b'is_ssxvc0_video_close(0):0')]:need(msg in rows[n],'Actual log anchor differs '+str(n))
    need(c['frames']==[] and c['rc']==1 and 'HDMI_DPU_FB_BRIDGE_ID_PASS; physical output not established' in t and 'HDMI_HPD_LOW; monitor/cable not connected' in t and 'CAMERA_QUERYCAP_SENSOR_VC0_PASS' in t and 'CAMERA_IDLE_STATE_PASS' in t,'Expected partial results absent')
    need('already clk on' not in k.decode() and 'is_sensor_runtime_suspend():-22' not in k.decode(),'Unexpected prior PM fault')
    return k

def transform(raw,cis):
    need(sha(raw)==PERI_SHA and sha(cis)==CIS_SHA,'Exact reviewed source differs')
    s=raw.decode();c=cis.decode()
    a=c.index('static struct is_cis_ops cis_ops = {');b=c.index('\n};',a);ops=c[a:b]
    need(set(re.findall(r'\.(cis_\w+)\s*=',ops))=={'cis_init','cis_log_status','cis_set_global_setting','cis_mode_change','cis_stream_on','cis_stream_off'},'CIS ops differ')
    need('static bool aec = true;' in c and 'ov5647_apply_exposure(cis);' in c and '0x3503, 0x00' in c,'Sensor AEC ownership differs')
    need('num_data = sensor_peri->cis.exp_gain_cnt;' in s and 'invalid exp_gain_count(%d)' in s,'Framework count contract differs')
    return once(s,ANCHOR,REPLACEMENT).encode()

def prepare_payload(raw,ko=None,out=None):
    need(sha(raw)==PREP_SHA,'Retained prepared tar differs')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as z:
        ms=z.getmembers();need(len(ms)==4 and {m.name for m in ms}=={'fimc-is.ko','camera-run.py.candidate','finite.py.candidate','manifest.json'} and all(m.isfile() and m.size<16*1024*1024 for m in ms),'Prepared inventory differs')
        d={m.name:z.extractfile(m).read() for m in ms}
    mf=json.loads(d.pop('manifest.json'));need(mf['files']=={n:[len(v),sha(v)] for n,v in d.items()} and sha(d['fimc-is.ko'])==OLDKO,'Prepared manifest differs')
    need(sha(d['camera-run.py.candidate'])=='f38413108110ca07da4e97362f2e5faf7cef8d1db0f64fd9b5f2a839bd027fde' and sha(d['finite.py.candidate'])=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b','Prepared code differs')
    src=d['camera-run.py.candidate'].decode();need(src.count('KO_SHA='+repr(OLDKO))==1 and src.count('KO_SIZE=7640248')==1,'Payload update anchors differ')
    if ko is None:return
    src=once(src,'KO_SHA='+repr(OLDKO),'KO_SHA='+repr(sha(ko)));src=once(src,'KO_SIZE=7640248','KO_SIZE='+str(len(ko)))
    compile(src,'new runtime candidate','exec');d['camera-run.py.candidate']=src.encode();d['fimc-is.ko']=ko
    mf['files']={n:[len(v),sha(v)] for n,v in d.items()};mf['remaining']=['R20 fresh-state controller and sensor-owned exposure evidence','camera DVFS table and CSI timing unresolved','hardware acceptance']
    d['manifest.json']=json.dumps(mf,sort_keys=True,indent=2).encode()
    with tarfile.open(out,'x:gz',format=tarfile.USTAR_FORMAT) as z:
        for n,v in d.items():
            m=tarfile.TarInfo(n);m.size=len(v);m.mode=0o600;z.addfile(m,io.BytesIO(v))
    with tarfile.open(out,'r:gz') as z:need(z.getnames()==list(d) and all(z.extractfile(n).read()==v for n,v in d.items()),'New tar roundtrip mismatch')
    return mf

def main(note):
    need(os.geteuid()!=0 and not sys.argv[1:],'Run ordinary WSL user, no args')
    evidence(checked(P/ZIP,ZIP_SHA));note('R20_ACTUAL_EXPOSURE_FAULT_EVIDENCE_PASS')
    log=checked(P/OLDLOG,OLDLOG_SHA).decode();rows=re.findall(r'(?m)^\[HOST\] CAMERA_PM_BALANCE_HOST_BUILD_PASS (.+)$',log)
    need(len(rows)==1 and 'HOST_ONLY_COMPLETE' in log and 'STOP:' not in log,'R18 build log incomplete');r=json.loads(rows[0])
    old=W/'pm-balance-candidate';dst=W/'raw-exposure-candidate';src=W/'vendor-src';out=W/'build';mod=src/CAM
    need(all(p.is_dir() and p.resolve()==p for p in (W,old,src,out,mod)) and not os.path.lexists(dst),'Workspace/previous attempt differs')
    need(json.loads((old/'ready.json').read_text())==r and r['module_sha256']==OLDKO and r['full_sha256']==OLDFULL and r['patch_sha256']==OLDPATCH and r['source_sha256']==SENSOR_SHA and r['release']==REL and r['objects']==112 and r['exports']==52 and r['imports']==309 and r['payload_sha256']==PREP_SHA,'R18 ready differs')
    checked(old/'fimc-is.ko',OLDKO);checked(old/'fimc-is.full.ko',OLDFULL);checked(mod/'fimc-is.ko',OLDFULL)
    patch=checked(old/'pm-balance.patch',OLDPATCH);checked(old/'build.log','6f732fe3fff8a0cf558c58c00444b2290f1dc552b161763cee393a783942c5f0')
    checked(mod/SENSOR,SENSOR_SHA)
    # Exact full prior worktree diff, archived source identity, and scoped source.
    with zipfile.ZipFile(io.BytesIO(checked(P/CLOSURE,CLOSURE_SHA))) as z:
        need(z.testzip() is None,'Source closure CRC');before=checked(mod/PERI,PERI_SHA);need(z.read('source/'+PERI)==before,'Peri source differs')
    with zipfile.ZipFile(io.BytesIO(checked(P/ARCH,ARCH_SHA))) as z:
        need(z.testzip() is None,'Integration archive CRC');cis=checked(mod/CIS,CIS_SHA);need(z.read('source/'+str(CAM/CIS))==cis,'CIS source differs')
    after=transform(before,cis)
    prep=checked(P/PREP,PREP_SHA);prepare_payload(prep)
    dma=load(P/'e850-build-camera-dma-ownership.py','92471a3ca58071f69c2b9f48d44666e319d36e621c7a47196e0bfd5fda75051b')
    b=load(P/'e850-build-camera.py','d6fec3d101b625cf579a124bef228a430e32df330600e83b56b8ada26a1cfd49')
    h=b.load(P/'e850-r3-ems-candidate-build.py',b.HELPER_SHA)
    need(b.CAM==CAM and b.REL==REL and b.BASE==W.parent and h.HEAD==b.HEAD,'Prior helper identity differs')
    diff=b.checked(h.W/'combined.diff',h.DIFF_SHA);h.baseline(diff)
    need(h.git(src,'rev-parse','HEAD').decode().strip()==b.HEAD and h.git(src,'diff','--cached','--binary','HEAD')==diff and h.git(src,'diff','--binary')==patch,'Prior worktree patch differs')
    data,querycap,scope,conf,ex,objects=b.review(b.checked(P/b.EVID,b.EVID_SHA))
    need(len(objects)==112 and len(b.exports(ex))==52,'Original object/export contract differs')
    arch=checked(P/ARCH,ARCH_SHA)
    with zipfile.ZipFile(io.BytesIO(arch)) as z:sym=z.read('build/Module.symvers');graph=json.loads(z.read('module-graph.json'))
    need(sha(sym)==b.SYM and b.exports(sym)==b.exports(ex),'Original ABI differs')
    need(graph['modules']['is_cis_ov5647']['sha256']==CIS_KO_SHA,'Original CIS module identity differs')
    allsyms=b.symbols(sym);filtered=b''.join(l for l in sym.splitlines(keepends=True) if not l.split()[2].endswith(b'/fimc-is'))
    need(b.digest(out/'Module.symvers')==sha(filtered) and b.digest(out/'.config')==b.CONF and (out/'include/config/kernel.release').read_text().strip()==REL,'Prepared build differs')
    need(b.object_list((mod/'fimc-is.mod').read_bytes())==objects and b.exports((mod/'Module.symvers').read_bytes())==b.exports(ex),'Existing composite differs')
    llvm=Path(h.LLVM);env=dict(os.environ,PATH=str(llvm)+':'+os.environ['PATH'])
    for k in ('KCONFIG_CONFIG','KBUILD_OUTPUT','KBUILD_SRC','KBUILD_EXTMOD','KBUILD_EXTRA_SYMBOLS','KBUILD_KCONFIG','KBUILD_MODPOST_WARN','KBUILD_MODPOST_NOFINAL','KBUILD_NOCMDDEP','MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','KBUILD_SIGN_PIN','KBUILD_BUILD_VERSION','KBUILD_BUILD_TIMESTAMP','KBUILD_BUILD_USER','KBUILD_BUILD_HOST','AMIGO_VER'):env.pop(k,None)
    for c in ('make','git','modinfo','modprobe'):need(shutil.which(c,path=env['PATH']) is not None,'Missing tool '+c)
    for c in ('clang','ld.lld','llvm-strip','llvm-readelf'):need((llvm/c).is_file() and os.access(llvm/c,os.X_OK),'Missing LLVM '+c)
    need('r450784e' in b.run([llvm/'clang','--version'],env).decode() and '14.0.7' in b.run([llvm/'ld.lld','--version'],env).decode(),'Toolchain differs')
    fields=b.fields(old/'fimc-is.ko',env);imports=b.import_versions(old/'fimc-is.ko',env)
    need(len(imports)==309 and not fields['signer'] and fields['vermagic']==h.VERMAGIC and b.verify_module(mod/'fimc-is.ko',fields,imports,allsyms,llvm,env)==309,'Existing ABI differs')
    need(shutil.disk_usage(W).free>=2*1024**3,'Need 2 GiB free')
    note('R20_BUILD_INPUTS_PASS; prior ABI, module and source preserved')
    dst.mkdir();backup=dst/'previous';backup.mkdir()
    (backup/PERI.replace('/','_')).write_bytes(before);shutil.copyfile(mod/'fimc-is.ko',backup/'fimc-is.full.ko');(backup/'pm-balance.patch').write_bytes(patch)
    need(sha((backup/PERI.replace('/','_')).read_bytes())==sha(before) and b.digest(backup/'fimc-is.full.ko')==OLDFULL and b.digest(backup/'pm-balance.patch')==OLDPATCH,'Backup differs')
    dma.atomic_replace(mod/PERI,after);note('R20_EXPOSURE_SOURCE_CHANGE '+sha(before)+' -> '+sha(after))
    newpatch=h.git(src,'diff','--binary');(dst/'raw-exposure.patch').write_bytes(newpatch)
    cmd=['make','-C',str(src),'O='+str(out),*h.FLAGS,'M='+str(mod),'-j2','modules']
    b.build(cmd,env,dst/'build.log',note,3600)
    need([p.relative_to(mod).as_posix() for p in sorted(mod.rglob('*.ko'))]==['fimc-is.ko'],'Composite module output differs')
    need(b.object_list((mod/'fimc-is.mod').read_bytes())==objects and b.exports((mod/'Module.symvers').read_bytes())==b.exports(ex) and len(b.symbols((mod/'Module.symvers').read_bytes()))==52,'Object/export ABI differs')
    ko=mod/'fimc-is.ko';need(b.verify_module(ko,fields,imports,allsyms,llvm,env)==309 and b.digest(ko)!=OLDFULL and not ko.read_bytes().endswith(b'~Module signature appended~\n'),'New full module differs/ABI failed')
    full=dst/'fimc-is.full.ko';shutil.copyfile(ko,full);need(b.digest(full)==b.digest(ko),'Full copy differs')
    compact=dst/'fimc-is.ko';b.run([llvm/'llvm-strip','--strip-debug','-o',compact,ko],env,180)
    need(0<compact.stat().st_size<=full.stat().st_size and b.digest(compact)!=OLDKO and b.verify_module(compact,fields,imports,allsyms,llvm,env)==309,'New compact module ABI differs')
    need(b.digest(mod/PERI)==sha(after) and h.git(src,'diff','--binary')==newpatch and h.git(src,'diff','--cached','--binary','HEAD')==diff,'Source changed during build')
    checked(mod/SENSOR,SENSOR_SHA);checked(mod/CIS,CIS_SHA)
    need(b.digest(out/'.config')==b.CONF and b.digest(out/'Module.symvers')==sha(filtered) and (out/'include/config/kernel.release').read_text().strip()==REL,'Config/release/symbols changed')
    checked(old/'fimc-is.ko',OLDKO);checked(old/'fimc-is.full.ko',OLDFULL);checked(old/'pm-balance.patch',OLDPATCH);h.baseline(diff)
    payload=P/('e850-camera-exposure-prepared-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.tar.gz')
    mf=prepare_payload(prep,compact.read_bytes(),payload)
    res={'kind':'HOST_ONLY_NOT_FOR_INSTALL','work':str(dst),'module':str(compact),'module_size':compact.stat().st_size,'module_sha256':b.digest(compact),'full_sha256':b.digest(full),'patch_sha256':sha(newpatch),'source_sha256':sha(after),'previous_module_sha256':OLDKO,'config_sha256':b.CONF,'symvers_sha256':b.SYM,'objects':112,'exports':52,'imports':309,'release':REL,'payload':str(payload),'payload_sha256':b.digest(payload),'payload_files':mf['files']}
    (dst/'ready.json').write_text(json.dumps(res,indent=2,sort_keys=True)+'\n')
    note('CAMERA_RAW_EXPOSURE_HOST_BUILD_PASS '+json.dumps(res,sort_keys=True));note('HOST_ONLY_COMPLETE; no target I/O, no module unload or reboot')
if __name__=='__main__':
    log=P/('e850-camera-exposure-build-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log');rc=0
    with log.open('x') as f:
        def note(s):
            s='[HOST] '+str(s);print(s,flush=True);f.write(s+'\n');f.flush()
        try:main(note)
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e));rc=1
        finally:note('UPLOAD ONLY '+str(log))
    sys.exit(rc)

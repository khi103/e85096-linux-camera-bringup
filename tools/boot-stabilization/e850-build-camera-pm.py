#!/usr/bin/env python3
"""R18: balance unselected sensor1 runtime PM; reuse R16 build, no target I/O."""
import hashlib,io,json,os,re,shutil,sys,time,types,zipfile,tarfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
W=Path.home()/'soc-project/linux510-out-base/r3-camera-lifecycle-g9dbmzzy'
CAM=Path('drivers/media/platform/exynos/camera')
SENSOR='is-device-sensor_v2.c'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
ZIP='e850-integrated-trial-20261211-233845-1600cc.zip'
ZIP_SHA='81ab944ed46523b5efb3a98b9e84ff7fa8adb9d8af8371983ffebe5f6cf189f6'
OLDLOG='e850-camera-dma-ownership-build-20261211-172755-10b5d9.log'
OLDLOG_SHA='a165dc3e1b74c4955c01e4609540ca8c791bc1957615ab1ec9d904bd660446a7'
OLDKO='403c2bab898d3d68cc3b6d4f9665b0c20f12228a6a19d5d6130d1f15e3d85c8f'
OLDFULL='e8b9d796595ef605636da0af0b3deaf7b83676d30332930835cef5090a0953c3'
OLDPATCH='dc655500370d7f58b382bc73f2a68249608fd46f96895d0ea0aeb4739d232cd7'
FUNCTION_SHA='2ce79d032634b122fa9ccaf388d366f8fba06dd6b53a3fb25d7818ea305b67be'
PREP='e850-camera-ownership-prepared-20261211-232123-73c206.tar.gz'
PREP_SHA='1caeb2b34109c03a87bcd1fd32a86452e20da828dbcb8309048c371e530e4134'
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
def evidence(raw):
    need(sha(raw)==ZIP_SHA,'Actual experiment ZIP differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and set(z.namelist())=={'session.log','integrated-uart.log','target-result.zip','transfer.log'},'Outer archive differs')
        need(b'UART_INTEGRATED_CPU8_PASS' in z.read('integrated-uart.log') and b'CAMERA_TMPFS_TRANSFER_PASS' in z.read('transfer.log'),'Earlier gate evidence absent')
        inner=z.read('target-result.zip')
    need(sha(inner)=='67db2d127daeab435f32913a4e8ab8be52773f8cc555fd5dbd9fb310a40cd61c','Target ZIP differs')
    with zipfile.ZipFile(io.BytesIO(inner)) as z:
        need(z.testzip() is None,'Target ZIP CRC')
        mf=json.loads(z.read('result.json'));need(mf['runtime_rc']==1 and mf['boot_id']=='33a69d9a-6afe-4795-b6d2-41d499d6a8ec','Actual target result differs')
        need(set(z.namelist())==set(mf['records'])|{'result.json'},'Target inventory differs')
        for n,v in mf['records'].items():
            b=z.read(n);need([len(b),sha(b)]==v,'Target member differs '+n)
        k=z.read('kernel.kmsg');t=z.read('runtime.log').decode()
        need(json.loads(z.read('cycle0.json'))['frames']==[],'Unexpected frames')
    rec={int(m[1]):m[2] for m in re.finditer(rb'(?m)^\d+,(\d+),\d+,[^;\n]*;([^\n]*)',k)}
    need(list(rec)==list(range(1616)),'Kernel sequence differs')
    for n,msg in [(1572,b'sub module is NULL'),(1573,b'is_sensor_g_module is fail(-22)'),(1574,b'is_sensor_runtime_suspend():-22'),(1587,b'already clk on'),(1600,b'OV5647 chip ID 0x5647'),(1612,b'is_sensor_runtime_suspend():0')]:need(msg in rec[n],'Fault anchor differs '+str(n))
    need('HDMI_BLOCKED inactive dependencies: exynos_devfreq,exynos_pd_dbg' in t and 'CAMERA_QUERYCAP_SENSOR_VC0_PASS' in t,'Actual peripheral/probe evidence differs')
    return k
# Only normal, unselected sensor1 with no GPIO, stream or standalone QoS state.
COND='''device->device_id == 1 &&
		device->pdata && device->pdata->scenario == SENSOR_SCENARIO_NORMAL &&
		!device->subdev_module &&
		!test_bit(IS_SENSOR_S_INPUT, &device->state) &&
		!test_bit(IS_SENSOR_S_CONFIG, &device->state) &&
		!test_bit(IS_SENSOR_GPIO_ON, &device->state) &&
		!test_bit(IS_SENSOR_FRONT_START, &device->state) &&
		!test_bit(IS_SENSOR_BACK_START, &device->state) &&
		!test_bit(IS_SENSOR_STAND_ALONE, &device->state)'''
def transform(raw):
    s=raw.decode();a='int is_sensor_runtime_suspend(struct device *dev)\n{'
    need(s.count(a)==1,'Suspend function missing/duplicated');i=s.index(a);j=s.index('\n}',i)+2;t=s[i:j]
    need(sha(t.encode())==FUNCTION_SHA,'Suspend body differs from reviewed source')
    t=once(t,'\tint ret = 0;','\tint ret = 0;\n\tint query_ret = 0;\n\tbool query_only;')
    t=once(t,'\tret = is_sensor_runtime_suspend_pre(dev);','\tquery_only = '+COND+';\n\tret = is_sensor_runtime_suspend_pre(dev);')
    t=once(t,'\tif (ret)\n\t\terr("is_sensor_runtime_suspend_pre is fail(%d)", ret);','\tif (ret) {\n\t\terr("is_sensor_runtime_suspend_pre is fail(%d)", ret);\n\t\tif (query_only)\n\t\t\tquery_ret = ret;\n\t}')
    anchor='\tret = is_sensor_g_module(device, &module);'
    t=once(t,anchor,'''\t/* QUERYCAP-only close: no selected module or GPIO to release.
	 * Balance the CSI/internal clock acquired by runtime resume.
	 * Never clear clock state manually or hide a power error.
	 */
	if (query_only) {
		if (ret && !query_ret)
			query_ret = ret;
		if (!query_ret && test_bit(IS_SENSOR_ICLK_ON, &device->state))
			query_ret = is_sensor_iclk_off(device);
		if (query_ret)
			merr("unselected sensor clock suspend failed(%d)", device, query_ret);
		else
			minfo("E850_QUERY_ONLY_PM_BALANCED", device);
		ret = query_ret;
		goto p_err;
	}

'''+anchor)
    t=once(t,'\tminfo("[SS%d:D] %s():%d\\n", device, device->device_id, __func__, ret);\n\treturn 0;','\tif (query_only && query_ret)\n\t\tret = query_ret;\n\tminfo("[SS%d:D] %s():%d\\n", device, device->device_id, __func__, ret);\n\treturn query_only ? ret : 0;')
    return (s[:i]+t+s[j:]).encode()
def prepare_payload(raw,ko=None,out=None):
    need(sha(raw)==PREP_SHA,'Retained prepared tar differs')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as z:
        ms=z.getmembers();need(len(ms)==4 and {m.name for m in ms}=={'fimc-is.ko','camera-run.py.candidate','finite.py.candidate','manifest.json'} and all(m.isfile() and m.size<16*1024*1024 for m in ms),'Prepared inventory differs')
        d={m.name:z.extractfile(m).read() for m in ms}
    mf=json.loads(d.pop('manifest.json'));need(mf['files']=={n:[len(v),sha(v)] for n,v in d.items()} and sha(d['fimc-is.ko'])==OLDKO,'Prepared manifest differs')
    need(sha(d['camera-run.py.candidate'])=='c66e79a0168a1eb877aa52accab879745a5e5f7f56c148ee790285c0b8865275' and sha(d['finite.py.candidate'])=='4d5e2a5b8ed5627aed38c8311ac957be5ba13e56f27f6394137340a1cf0df67b','Prepared code differs')
    src=d['camera-run.py.candidate'].decode();need(src.count('KO_SHA='+repr(OLDKO))==1 and src.count('KO_SIZE=7639776')==1,'Payload update anchors differ')
    if ko is None:return
    src=once(src,'KO_SHA='+repr(OLDKO),'KO_SHA='+repr(sha(ko)));src=once(src,'KO_SIZE=7639776','KO_SIZE='+str(len(ko)))
    compile(src,'new runtime candidate','exec');d['camera-run.py.candidate']=src.encode();d['fimc-is.ko']=ko
    mf['files']={n:[len(v),sha(v)] for n,v in d.items()};mf['remaining']=['fresh-state controller with strict PM gate','HDMI dependency activation review','hardware acceptance']
    d['manifest.json']=json.dumps(mf,sort_keys=True,indent=2).encode()
    with tarfile.open(out,'x:gz',format=tarfile.USTAR_FORMAT) as z:
        for n,v in d.items():
            m=tarfile.TarInfo(n);m.size=len(v);m.mode=0o600;z.addfile(m,io.BytesIO(v))
    with tarfile.open(out,'r:gz') as z:need(z.getnames()==list(d) and all(z.extractfile(n).read()==v for n,v in d.items()),'New tar roundtrip mismatch')
    return mf

def main(note):
    need(os.geteuid()!=0 and not sys.argv[1:],'Run ordinary WSL user, no args')
    evidence(checked(P/ZIP,ZIP_SHA));note('R18_ACTUAL_PM_FAULT_EVIDENCE_PASS')
    log=checked(P/OLDLOG,OLDLOG_SHA).decode();rows=re.findall(r'(?m)^\[HOST\] CAMERA_DMA_OWNERSHIP_HOST_BUILD_PASS (.+)$',log)
    need(len(rows)==1 and 'HOST_ONLY_COMPLETE' in log and 'STOP:' not in log,'R16 build log incomplete');r=json.loads(rows[0])
    old=W/'dma-ownership-candidate';dst=W/'pm-balance-candidate';src=W/'vendor-src';out=W/'build';mod=src/CAM
    need(all(p.is_dir() and p.resolve()==p for p in (W,old,src,out,mod)) and not os.path.lexists(dst),'Workspace/previous attempt differs')
    need(json.loads((old/'ready.json').read_text())==r and r['module_sha256']==OLDKO and r['full_sha256']==OLDFULL and r['patch_sha256']==OLDPATCH and r['release']==REL and r['objects']==112 and r['exports']==52 and r['imports']==309,'R16 ready differs')
    checked(old/'fimc-is.ko',OLDKO);checked(old/'fimc-is.full.ko',OLDFULL);checked(mod/'fimc-is.ko',OLDFULL)
    patch=checked(old/'dma-ownership.patch',OLDPATCH);checked(old/'build.log','2cfdda92a8e411759ae6ebe294e8d355f40b79455c33d32b66408efe21417369')
    for n,v in r['source_changes'].items():checked(mod/n,v['after'])
    before=checked(mod/SENSOR,r['source_changes'][SENSOR]['after']);after=transform(before)
    prep=checked(P/PREP,PREP_SHA);prepare_payload(prep)
    dma=load(P/'e850-build-camera-dma-ownership.py','92471a3ca58071f69c2b9f48d44666e319d36e621c7a47196e0bfd5fda75051b')
    b=load(P/'e850-build-camera.py','d6fec3d101b625cf579a124bef228a430e32df330600e83b56b8ada26a1cfd49')
    h=b.load(P/'e850-r3-ems-candidate-build.py',b.HELPER_SHA)
    need(b.CAM==CAM and b.REL==REL and b.BASE==W.parent and h.HEAD==b.HEAD,'Prior helper identity differs')
    diff=b.checked(h.W/'combined.diff',h.DIFF_SHA);h.baseline(diff)
    need(h.git(src,'rev-parse','HEAD').decode().strip()==b.HEAD and h.git(src,'diff','--cached','--binary','HEAD')==diff and h.git(src,'diff','--binary')==patch,'Prior worktree patch differs')
    data,querycap,scope,conf,ex,objects=b.review(b.checked(P/b.EVID,b.EVID_SHA))
    need(len(objects)==112 and len(b.exports(ex))==52,'Original object/export contract differs')
    arch=checked(P/'e850-r3-integration-20261209-134150-bf2663.zip','104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9')
    with zipfile.ZipFile(io.BytesIO(arch)) as z:sym=z.read('build/Module.symvers');graph=json.loads(z.read('module-graph.json'))
    need(sha(sym)==b.SYM and b.exports(sym)==b.exports(ex),'Original ABI differs')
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
    note('R18_BUILD_INPUTS_PASS; prior ABI, module and source preserved')
    for n in ('exynos_devfreq','exynos_pd_dbg','mali_kbase'):
        note('PERIPHERAL_DEPENDENCY '+n+' '+json.dumps(graph['modules'][n],sort_keys=True))
    dst.mkdir();backup=dst/'previous';backup.mkdir()
    (backup/SENSOR).write_bytes(before);shutil.copyfile(mod/'fimc-is.ko',backup/'fimc-is.full.ko');(backup/'dma-ownership.patch').write_bytes(patch)
    need(sha((backup/SENSOR).read_bytes())==sha(before) and b.digest(backup/'fimc-is.full.ko')==OLDFULL and b.digest(backup/'dma-ownership.patch')==OLDPATCH,'Backup differs')
    dma.atomic_replace(mod/SENSOR,after);note('R18_PM_SOURCE_CHANGE '+sha(before)+' -> '+sha(after))
    newpatch=h.git(src,'diff','--binary');(dst/'pm-balance.patch').write_bytes(newpatch)
    cmd=['make','-C',str(src),'O='+str(out),*h.FLAGS,'M='+str(mod),'-j2','modules']
    b.build(cmd,env,dst/'build.log',note,3600)
    need([p.relative_to(mod).as_posix() for p in sorted(mod.rglob('*.ko'))]==['fimc-is.ko'],'Composite module output differs')
    need(b.object_list((mod/'fimc-is.mod').read_bytes())==objects and b.exports((mod/'Module.symvers').read_bytes())==b.exports(ex) and len(b.symbols((mod/'Module.symvers').read_bytes()))==52,'Object/export ABI differs')
    ko=mod/'fimc-is.ko';need(b.verify_module(ko,fields,imports,allsyms,llvm,env)==309 and b.digest(ko)!=OLDFULL and not ko.read_bytes().endswith(b'~Module signature appended~\n'),'New full module differs/ABI failed')
    full=dst/'fimc-is.full.ko';shutil.copyfile(ko,full);need(b.digest(full)==b.digest(ko),'Full copy differs')
    compact=dst/'fimc-is.ko';b.run([llvm/'llvm-strip','--strip-debug','-o',compact,ko],env,180)
    need(0<compact.stat().st_size<=full.stat().st_size and b.digest(compact)!=OLDKO and b.verify_module(compact,fields,imports,allsyms,llvm,env)==309,'New compact module ABI differs')
    need(b.digest(mod/SENSOR)==sha(after) and h.git(src,'diff','--binary')==newpatch and h.git(src,'diff','--cached','--binary','HEAD')==diff,'Source changed during build')
    for n,v in r['source_changes'].items():
        if n!=SENSOR:checked(mod/n,v['after'])
    need(b.digest(out/'.config')==b.CONF and b.digest(out/'Module.symvers')==sha(filtered) and (out/'include/config/kernel.release').read_text().strip()==REL,'Config/release/symbols changed')
    checked(old/'fimc-is.ko',OLDKO);checked(old/'fimc-is.full.ko',OLDFULL);checked(old/'dma-ownership.patch',OLDPATCH);h.baseline(diff)
    payload=P/('e850-camera-pm-prepared-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.tar.gz')
    mf=prepare_payload(prep,compact.read_bytes(),payload)
    res={'kind':'HOST_ONLY_NOT_FOR_INSTALL','work':str(dst),'module':str(compact),'module_size':compact.stat().st_size,'module_sha256':b.digest(compact),'full_sha256':b.digest(full),'patch_sha256':sha(newpatch),'source_sha256':sha(after),'previous_module_sha256':OLDKO,'config_sha256':b.CONF,'symvers_sha256':b.SYM,'objects':112,'exports':52,'imports':309,'release':REL,'payload':str(payload),'payload_sha256':b.digest(payload),'payload_files':mf['files']}
    (dst/'ready.json').write_text(json.dumps(res,indent=2,sort_keys=True)+'\n')
    note('CAMERA_PM_BALANCE_HOST_BUILD_PASS '+json.dumps(res,sort_keys=True));note('HOST_ONLY_COMPLETE; no target I/O, no module unload or reboot')
if __name__=='__main__':
    log=P/('e850-camera-pm-build-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log');rc=0
    with log.open('x') as f:
        def note(s):
            s='[HOST] '+str(s);print(s,flush=True);f.write(s+'\n');f.flush()
        try:main(note)
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e));rc=1
        finally:note('UPLOAD ONLY '+str(log))
    sys.exit(rc)

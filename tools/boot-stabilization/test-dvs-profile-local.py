#!/usr/bin/env python3
"""Local exact result/source replay plus synthetic packaging/guard tests; no WSL or board."""
import ast, hashlib, importlib.util, io, json, pathlib, tempfile, types, zipfile, tarfile, binascii
p=pathlib.Path(__file__).with_name('e850-prepare-dvs-profile.py');sp=importlib.util.spec_from_file_location('m',p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
inputs=p.parent/'dvs-profile-inputs';raw=(p.parent/m.LOG).read_bytes();r=m.record(raw);assert r['files']==m.MODULES
args=m.saved_args((inputs/m.DEFAULT).read_bytes());assert args.endswith('e850.core_test=1')
old=inputs/'e850-prepare-autonomous-platform.py';assert hashlib.sha256(old.read_bytes()).hexdigest()=='d9563f56afadb38d9833c68aab762942bd7efaaa27feff3cd8f061c2ba008e93'
s=next(ast.literal_eval(x.value) for x in ast.parse(old.read_text()).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='STARTUP' for t in x.targets));code=m.adapt(s);tree=ast.parse(code)
func={x.name:x for x in tree.body if isinstance(x,ast.FunctionDef)}
main=ast.unparse(func['main']);assert main.index('dvs_preflight()')<main.index('paths = files()')<main.index('activate_one(')
assert main.index('E850-APPROVED-DVS-TRIAL')<main.index('activate_one(') and '7-0010/driver/module' in main and 'is_cis_s5krc1s' in main
assert 'e850-dvs-startup.kmsg' in code.decode() and 'E850-APPROVED-COLD-TRIAL' not in code.decode()
for k in ('state','temps','dt_preflight','identity','rootpath','files','activate_one'):
 a=next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==k)
 if k=='state':continue
 assert ast.dump(a)==ast.dump(func[k]),k
with zipfile.ZipFile(inputs/'e850-platform-acceptance-20261212-010659-1c93ae.zip') as z:
 mf=json.loads(z.read('boot-input-manifest.json'))
assert mf['bootargs_trial'].endswith(' '+args)
for n,(size,h,*_) in m.BOOT_FILES.items():assert mf['files'][n]==[size,h]
rejections=0
def reject(fn):
 global rejections
 try:fn()
 except (RuntimeError,FileNotFoundError,FileExistsError,ValueError):rejections+=1;return
 raise AssertionError('Expected reject')
reject(lambda:m.record(raw+b'x'));reject(lambda:m.adapt(s.replace('def rootpath():','def rootpath_changed():')))
base={'release':m.REL,'bootargs':mf['bootargs_trial'],'baseline':['baseline'],'builtin':[],'modules':[{'name':n,'path':n+'.ko','depends':['baseline']} for n in m.ORDER]}
meta={f:{'name':n,'vermagic':m.VERMAGIC,'depends':dep,'softdep':'','firmware':'','signer':''} for f,n,dep in [('fimc-is.ko','fimc_is','baseline'),('is-cis-s5krc1s.ko','is_cis_s5krc1s','fimc_is')]}
plan=m.module_plan(base,meta);assert plan['modules'][18]['name']=='is_cis_s5krc1s';assert base['modules'][18]['name']=='is_cis_ov5647'
import copy
for k,v in [('depends','unknown'),('name','bad'),('vermagic','bad'),('signer','unknown'),('firmware','unknown')]:
 bad=copy.deepcopy(meta);bad['is-cis-s5krc1s.ko'][k]=v;reject(lambda:m.module_plan(base,bad))
# Boot bytes are synthetic; manifest identities above checked against the actual archive.
orig=m.BOOT_FILES;files={n:('fixture '+n).encode() for n in orig};m.BOOT_FILES={n:(len(files[n]),m.sha(files[n]),'%08x'%(binascii.crc32(files[n])&0xffffffff),v[3],v[4]) for n,v in orig.items()}
try:
 prof=m.boot_profile(files,args,plan);assert prof['uboot_args']==args+' '+m.MASK and prof['linux_args']==mf['bootargs_trial']+' '+m.MASK
 reject(lambda:m.boot_profile(files,args,plan));bad=copy.deepcopy(base);bad['bootargs']='wrong';reject(lambda:m.boot_profile(files,args,bad))
finally:m.BOOT_FILES=orig
# Execute the actual generated DVS guard with a synthetic sysfs tree. The path
# adapter only redirects absolute /sys paths; original function body unchanged.
with tempfile.TemporaryDirectory() as tmp:
 t=pathlib.Path(tmp);DT=t/'sys/firmware/devicetree/base';MOD=t/'sys/module';sensor=DT/'is_sensor_s5krc1s@42';i2c=DT/'i2c@fixture/s5krc1s@10';vendor=DT/'camera@fixture/vender';mode=sensor/'modes/mode0';cell=lambda n:n.to_bytes(4,'big')
 def put(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 for n,v in [('is_sensor_s5krc1s',b'/is_sensor_s5krc1s@42\0'),('hsi2c_2',b'/i2c@fixture\0'),('exynos_is',b'/camera@fixture\0')]:put(DT/'__symbols__'/n,v)
 for p,b in [(sensor/'sensor_id',cell(42)),(sensor/'bitwidth',cell(8)),(sensor/'status',b'okay\0'),(sensor/'power_seq/use',cell(1)),(vendor/'front_sensor_id',cell(42)),(i2c/'reg',cell(16)),(i2c/'compatible',b'samsung,exynos-is-cis-s5krc1s\0'),(i2c/'id',cell(1)),(i2c/'setfile',b'setA\0'),(mode/'common',cell(8192)+cell(127)),(mode/'vc0',cell(0)+cell(0x2a)+cell(8192)+cell(127))]:put(p,b)
 client=t/'sys/bus/i2c/devices/7-0010';client.mkdir(parents=True);(client/'of_node').symlink_to(i2c,target_is_directory=True)
 status=types.SimpleNamespace(returncode=0,stdout='LoadState=masked\nActiveState=inactive\n');ns={'P':lambda v:t/str(v).lstrip('/') if str(v).startswith('/sys/') else pathlib.Path(v),'DT':DT,'MOD':MOD,'need':m.need,'read':lambda p:p.read_text().strip(),'subprocess':types.SimpleNamespace(run=lambda *a,**kw:status)};exec(compile(ast.Module(body=[func['dvs_preflight'],func['dvs_crc_guard']],type_ignores=[]),'guard fixture','exec'),ns)
 ns['dvs_preflight']()
 for v in ['LoadState=loaded\nActiveState=inactive\n','LoadState=masked\nActiveState=active\n']:
  status.stdout=v;reject(ns['dvs_preflight'])
 status.stdout='LoadState=masked\nActiveState=inactive\n';put(sensor/'sensor_id',cell(219));reject(ns['dvs_preflight']);put(sensor/'sensor_id',cell(42));put(mode/'vc0',cell(0)+cell(0x2b)+cell(8192)+cell(127));reject(ns['dvs_preflight']);put(mode/'vc0',cell(0)+cell(0x2a)+cell(8192)+cell(127));(t/'sys/bus/i2c/devices/7-0036').mkdir();reject(ns['dvs_preflight'])
 param=MOD/'fimc_is/parameters'
 for n,v in [('e850_csi_crc_keep','0'),('e850_csi_speed','0'),('e850_csi_settle','0'),('e850_csi_err_stop','10'),('e850_csi_crc_count','0')]:put(param/n,v.encode())
 ns['dvs_crc_guard']();put(param/'e850_csi_err_stop',b'0');reject(ns['dvs_crc_guard']);put(param/'e850_csi_err_stop',b'11');reject(ns['dvs_crc_guard']);put(param/'e850_csi_err_stop',b'10');put(param/'e850_csi_crc_keep',b'1');reject(ns['dvs_crc_guard'])
 pkg=t/'candidate.tar.gz';m.write_package(pkg,{'startup-dvs.py':code,'boot-profile.json':json.dumps(prof).encode()});assert pkg.exists();original_pkg=pkg.read_bytes();reject(lambda:m.write_package(pkg,{'a':b'x'}));assert pkg.read_bytes()==original_pkg;reject(lambda:m.write_package(t/'bad.tar.gz',{'authorized':b'bad'}))
print(f'LOCAL_PASS: actual DVS result/default/manifest/startup replay; {rejections} rejection fixtures; generated startup compile and AST; synthetic DVS sysfs/CRC and package roundtrip; actual WSL/board NOT RUN')

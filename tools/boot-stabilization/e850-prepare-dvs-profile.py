#!/usr/bin/env python3
"""Host-only assembly of a separate DVS trial profile. Never installs or boots it."""
import binascii, copy, hashlib, io, json, os, re, subprocess, sys, tarfile, tempfile, time, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OUT=Path.home()/'soc-project/linux510-out-base'
LOG='e850-dvs-compatible-build-20261212-032411-e_83jgus.log'
LOG_SHA='9ec55675656831a1ec48ea7bb67ef4eb673e6ee0ab122d43517b98b8730ad158'
DEFAULT='e850-platform-default-20261212-020352-ba4cf1.zip'
DEFAULT_SHA='0d78fc5520999b0b00077f794f5840c267e1a118cad2bd4380890466aa3e67a3'
PACKAGE='e850-autonomous-platform-20261212-013816-9abafe.tar.gz'
PACKAGE_SHA='3df1ce9fa7f96d0acb9d03928bda2a68b5dbdf2749acd4eebef49e479e6bb221'
CANDIDATE='r3-dvs-compatible-oneahpgc/candidate'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
VERMAGIC=REL+' SMP preempt mod_unload modversions aarch64'
MASK='systemd.mask=e850-platform.service'
MODULES={'fimc-is.full.ko':[57675936,'ab7af9d838150f552c29dfac9a38c364c573035a32c89b2820ecfb5e866600a1'],'fimc-is.ko':[7643512,'d914f0b7815f1925fb9f7c10b61210c5a0b3b0e4f104a73f37a13288d6985df4'],'is-cis-s5krc1s.ko':[677840,'3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a']}
BOOT_FILES={'boot/Image-r3':(46926148,'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1','7ab0f2cf','/boot/Image-r3','0x80000000'),'boot-kit/dvs.dtb':(160878,'1110b15a17811c64d8cc93fbff26f4c8946294f23129356d2ff6c301ccca82c8','822a70fa','/boot/e850-r3-tmu-trial/dvs.dtb','0x8c000000'),'boot-kit/trial-initramfs.cpio.gz':(2764600,'43f55b3e12f592c9528ee30ceca8588ce8d25c5fbe555999f726522475e3bbc9','1eb20199','/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz','0x8c300000')}
ORDER='phy_exynos_mipi samsung_iommu_group samsung_iommu samsung_dma_heap camerapp votf dma_buf_container exynos_btsops3830 exynos_bts exynos_devfreq exynos_pd_dbg fb cfbimgblt cfbcopyarea cfbfillrect dpu i2c_dev fimc_is is_cis_ov5647 mali_kbase gpu_cooling'.split()
DEPLOY='deployment/opt/e850-platform/'
CAP=160*1024*1024

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,limit=CAP):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Missing/unsafe input '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity mismatch '+str(p));return b
def record(raw):
    need(sha(raw)==LOG_SHA,'Build log differs');s=raw.decode().splitlines()
    need(s.count('BUILD_RC=0')==3 and 'DVS_ONLY_CONFIG_CHANGE_PASS' in s and s[0]=='DVS_SOURCE_AND_REVIEWED_MERGE_PASS' and s[-2]=='DVS_COMPATIBLE_PROVIDER_HOST_BUILD_ABI_PASS; HOST_ONLY_NOT_FOR_INSTALL; no board I/O' and not any(x.startswith('STOP:') for x in s),'DVS build PASS not established')
    rows=[x for x in s if x.startswith('DVS_CANDIDATE ')];need(len(rows)==1,'Candidate row differs')
    _,path,data=rows[0].split(' ',2);r=json.loads(data)
    need(path.endswith('/linux510-out-base/'+CANDIDATE) and r['files']==MODULES and r['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and r['runtime']=='NOT_RUN' and r['release']==REL and (r['provider_exports'],r['provider_imports'],r['cis_imports'])==(52,309,24),'Candidate metadata differs')
    return r

def saved_args(raw):
    need(sha(raw)==DEFAULT_SHA,'Saved profile archive differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'Saved archive CRC');env=json.loads(z.read('environment-plan.json'))['new'];s=z.read('session.log').decode();u=z.read('uart.log').decode(errors='replace')
        need('CPU8_SAVED_DEFAULT_AUTOMATIC_BOOT_PASS' in s and 'AUTOMATIC_BOOT_UART_PASS' in u,'Saved OV profile not established')
        with zipfile.ZipFile(io.BytesIO(z.read('target-result.zip'))) as t:
            need(t.testzip() is None,'Saved result CRC');r=json.loads(t.read('result.json'));need(r['rc']==0 and r['service']=={'ActiveState':'active','ConditionResult':'yes','ExecMainStatus':'0','Result':'success','SubState':'exited'},'Saved OV service not established')
    args=env['bootargs'];need(args.split().count('maxcpus=8')==1 and args.split().count('e850.core_test=1')==1 and 'systemd.mask=' not in args and '/ov5647.dtb' in env['e850_dtb'],'Unexpected default profile');return args

def members(raw):
    need(sha(raw)==PACKAGE_SHA,'Retained autonomous package differs')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        ms=t.getmembers();names=[m.name for m in ms];need(len(ms)==29 and len(names)==len(set(names)) and all(m.isfile() and 0<=m.size<CAP and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts for m in ms) and sum(m.size for m in ms)<CAP,'Autonomous package inventory differs')
        mf=json.load(t.extractfile('manifest.json'));need(mf['kind']=='AUTONOMOUS_PLATFORM_CANDIDATE_NOT_INSTALLED' and mf['activation_order']==ORDER and set(names)==set(mf['files'])|{'manifest.json'},'Autonomous manifest differs')
        files={n:t.extractfile(n).read() for n in mf['files']}
    for n,b in files.items():need([len(b),sha(b)]==mf['files'][n],'Autonomous member differs '+n)
    return files

def once(s,a,b):
    need(s.count(a)==1,'Startup anchor differs '+a[:90]);return s.replace(a,b,1)

DVS_GUARD=r'''def dvs_preflight():
    # Mask is for THIS boot only. Never write, disable or replace the OV unit.
    r=subprocess.run(['systemctl','show','e850-platform.service','-p','LoadState','-p','ActiveState'],capture_output=True,text=True,timeout=10)
    need(r.returncode==0 and dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)=={'LoadState':'masked','ActiveState':'inactive'},'OV service not masked/inactive; no DVS load')
    def sym(n):
        raw=(DT/'__symbols__'/n).read_bytes();need(raw.endswith(b'\0') and raw.count(b'\0')==1,'Bad DT symbol '+n)
        path=raw[:-1].decode();need(path.startswith('/') and '..' not in P(path).parts,'Bad DT path '+n);return DT/path.lstrip('/')
    def cell(n):return n.to_bytes(4,'big')
    sensor=sym('is_sensor_s5krc1s');need(sensor==DT/'is_sensor_s5krc1s@42' and not (DT/'__symbols__/is_sensor_ov5647').exists(),'Wrong physical-sensor DT profile')
    i2c=sym('hsi2c_2')/'s5krc1s@10';vendor=sym('exynos_is')/'vender';mode=sensor/'modes/mode0'
    for p,value in ((sensor/'sensor_id',cell(42)),(sensor/'bitwidth',cell(8)),(sensor/'status',b'okay\0'),(sensor/'power_seq/use',cell(1)),(vendor/'front_sensor_id',cell(42)),(i2c/'reg',cell(16)),(i2c/'compatible',b'samsung,exynos-is-cis-s5krc1s\0'),(i2c/'id',cell(1)),(i2c/'setfile',b'setA\0')):
        need(p.read_bytes()==value,'DVS DT differs '+str(p))
    need((mode/'common').read_bytes()[:8]==cell(8192)+cell(127) and (mode/'vc0').read_bytes()[:16]==cell(0)+cell(0x2a)+cell(8192)+cell(127),'DVS RAW8 geometry differs')
    need(not (P('/sys/bus/i2c/devices/7-0036')).exists(),'OV client still registered')
    need((P('/sys/bus/i2c/devices/7-0010/of_node')).resolve(strict=True)==i2c,'DVS I2C client differs')

def dvs_crc_guard():
    p=MOD/'fimc_is/parameters'
    for name in ('e850_csi_crc_keep','e850_csi_speed','e850_csi_settle'):
        need(read(p/name)=='0','Unexpected DVS CSI override '+name)
    need(read(p/'e850_csi_err_stop')=='10' and read(p/'e850_csi_crc_count')=='0','DVS CRC/stop gate differs')

'''

def adapt(s):
    # Actual previous startup source from the hash-pinned package, not an invented driver loader.
    s=once(s,"args=read('/proc/cmdline');need(args==PLAN['bootargs']+(' e850.platform=1' if activate else '') or (not activate and args==PLAN['bootargs']+' e850.platform=1'),'Boot args differ')","args=read('/proc/cmdline');need(args==PLAN['bootargs'],'DVS boot args differ')")
    s=once(s,'def rootpath():',DVS_GUARD+'def rootpath():')
    s=once(s,'    dt_preflight();paths=files();','    dt_preflight();dvs_preflight();paths=files();')
    s=once(s,"if activate:need((HERE/'authorized').is_file() and read(HERE/'authorized')=='E850-APPROVED-COLD-TRIAL','Explicit deployment authorization absent');need(not any((MOD/v['name']).exists() for v in PLAN['modules']) and not (MOD/'e850_tmu_init_read').exists(),'Unexpected module already loaded; no replay')","need(not any((MOD/v['name']).exists() for v in PLAN['modules']) and not (MOD/'is_cis_ov5647').exists() and not (MOD/'e850_tmu_init_read').exists(),'Unexpected module already loaded; no replay')\n    if activate:need((HERE/'authorized').is_file() and read(HERE/'authorized')=='E850-APPROVED-DVS-TRIAL','Explicit physical DVS trial approval absent')")
    s=once(s,"self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);","self.raw=P('/run/e850-dvs-startup.kmsg').open('xb');self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);")
    s=once(s,"m=re.match(rb'^\\d+,(\\d+),\\d+,[^;\\n]+;([^\\n]*)',b);","self.raw.write(b);self.raw.flush();need(self.raw.tell()<8*1024*1024,'Kmsg size bound');m=re.match(rb'^\\d+,(\\d+),\\d+,[^;\\n]+;([^\\n]*)',b);")
    s=once(s,'def close(self):os.close(self.fd)','def close(self):os.close(self.fd);self.raw.close()')
    s=once(s,"            if v['name']=='fimc_is':\n                end=", "            if v['name']=='fimc_is':\n                dvs_crc_guard();end=")
    s=once(s,"P('/sys/bus/i2c/devices/7-0036/driver/module')).resolve(strict=True).name=='is_cis_ov5647'","P('/sys/bus/i2c/devices/7-0010/driver/module')).resolve(strict=True).name=='is_cis_s5krc1s'")
    s=once(s,"state(True);mon.drain();npu_status();print('AUTONOMOUS_DRIVER_INIT_PASS; capture/display/acceleration/network NOT tested by this service'","state(True);dvs_preflight();dvs_crc_guard();mon.drain();npu_status();print('DVS_DRIVER_INIT_PASS; event capture/display/acceleration/network NOT tested'")
    s=once(s,'AUTONOMOUS_PREFLIGHT_PASS; no module load','DVS_PREFLIGHT_PASS; no module load')
    compile(s,'DVS startup candidate','exec');return s.encode()

def modinfo(p,k):
    r=subprocess.run(['modinfo','-F',k,str(p)],capture_output=True,text=True,timeout=10);need(r.returncode==0,'modinfo failed '+k+' '+str(p));return r.stdout.strip()

def module_plan(plan,meta):
    plan=copy.deepcopy(plan);need([x['name'] for x in plan['modules']]==ORDER and plan['release']==REL,'Old activation order differs')
    for x in plan['modules']:
        if x['name'] in ('fimc_is','is_cis_ov5647'):
            name='fimc_is' if x['name']=='fimc_is' else 'is_cis_s5krc1s';n='fimc-is.ko' if name=='fimc_is' else 'is-cis-s5krc1s.ko';v=meta[n]
            need(v['name']==name and v['vermagic']==VERMAGIC and not v['firmware'] and not v['signer'],'New module metadata differs '+n)
            x.update(name=name,path=n,bytes=MODULES[n][0],sha256=MODULES[n][1],local=True,vermagic=v['vermagic'],depends=[d.replace('-','_') for d in v['depends'].split(',') if d],softdep=v['softdep'])
    seen=set(plan['baseline'])|set(plan['builtin'])
    for x in plan['modules']:
        need(set(x['depends'])<=seen and x['name'] not in seen,'Unresolved/duplicate dependency '+x['name']);seen.add(x['name'])
    return plan

def boot_profile(files,args,plan):
    old=plan['bootargs'];need(old.endswith(' '+args) and old.split().count('maxcpus=8')==1 and MASK not in old,'Old Linux bootargs differ')
    plan['bootargs']=old+' '+MASK;boot=[]
    for n,(size,h,crc,target,addr) in BOOT_FILES.items():
        b=files[n];need(len(b)==size and sha(b)==h and '%08x'%(binascii.crc32(b)&0xffffffff)==crc,'Boot artifact differs '+n)
        boot.append({'target_path':target,'load_address':addr,'bytes':size,'crc32':crc,'sha256':h})
    return {'kind':'DVS_VOLATILE_PROFILE_NOT_FOR_BOOT_OR_INSTALL','uboot_args':args+' '+MASK,'linux_args':plan['bootargs'],'boot_files':boot,'saved_profile':'OV5647 remains unchanged','sensor':'S5KRC1S ID42, I2C7 address 0x10, physical full-power-isolated swap only','service':'OV e850-platform.service masked for trial boot only; verify actual mask before module load','transport':'RAW8 8192x127 mode0, strict CSI defaults','future_runtime':'Requires independent FTDI and physical recovery, safe power isolation, approved volatile boot/transfer/activation controller and monitored finite DVS capture; no authorization provided.'}

def write_package(dst,files):
    need('manifest.json' not in files and 'authorized' not in files,'Reserved/authorization file')
    data=dict(files);data['manifest.json']=(json.dumps({'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','files':{n:[len(b),sha(b)] for n,b in files.items()}},sort_keys=True,indent=2)+'\n').encode()
    with tarfile.open(dst,'x:gz',format=tarfile.USTAR_FORMAT) as t:
        for n,b in data.items():i=tarfile.TarInfo(n);i.size=len(b);i.mode=0o600;t.addfile(i,io.BytesIO(b))
    with tarfile.open(dst,'r:gz') as t:need(len(t.getmembers())==len(data) and set(t.getnames())==set(data) and all(t.extractfile(n).read()==b for n,b in data.items()),'Package roundtrip differs')

def main():
    if len(sys.argv)!=1:raise SystemExit('Usage: python3 -I e850-prepare-dvs-profile.py')
    need(os.geteuid()!=0,'Ordinary WSL user only')
    fd,logpath=tempfile.mkstemp(prefix='e850-dvs-profile-'+time.strftime('%Y%m%d-%H%M%S')+'-',suffix='.log',dir=P)
    with os.fdopen(fd,'w',encoding='utf-8',buffering=1) as f:
        def note(s):print(s,flush=True);print(s,file=f,flush=True)
        try:
            ready=record(checked(P/LOG,LOG_SHA,8192));d=OUT/CANDIDATE
            need(json.loads((d/'ready.json').read_text())==ready,'Actual ready.json differs')
            mods={n:checked(d/n,h) for n,(size,h) in MODULES.items()};need(all(len(mods[n])==v[0] for n,v in MODULES.items()),'DVS module size differs');note('DVS_BUILD_ARTIFACTS_PASS')
            args=saved_args(checked(P/DEFAULT,DEFAULT_SHA));files=members(checked(P/PACKAGE,PACKAGE_SHA));old=json.loads(files[DEPLOY+'startup-plan.json']);meta={n:{k:modinfo(d/n,k) for k in ('name','vermagic','depends','softdep','firmware','signer')} for n in ('fimc-is.ko','is-cis-s5krc1s.ko')}
            plan=module_plan(old,meta);prof=boot_profile(files,args,plan);code=adapt(files[DEPLOY+'startup.py'].decode());snapshot=files[DEPLOY+'snapshot.ko'];need(len(snapshot)==16712 and sha(snapshot)==plan['snapshot_sha'],'Snapshot identity differs')
            note('DVS_SEPARATE_BOOT_PROFILE_AND_STARTUP_READY; OV saved default unchanged')
            pkg=P/(Path(logpath).stem+'.tar.gz');payload={'boot-profile.json':(json.dumps(prof,sort_keys=True,indent=2)+'\n').encode(),'startup-plan.json':(json.dumps(plan,sort_keys=True,indent=2)+'\n').encode(),'startup-dvs.py':code,'fimc-is.ko':mods['fimc-is.ko'],'is-cis-s5krc1s.ko':mods['is-cis-s5krc1s.ko'],'snapshot.ko':snapshot,'dvs.dtb':files['boot-kit/dvs.dtb']}
            write_package(pkg,payload);note('DVS_PROFILE_PACKAGE_READY_NOT_FOR_INSTALL '+str(pkg)+' SHA256='+sha(pkg.read_bytes()));note('HOST_ONLY_COMPLETE; no board I/O, no build, no install or boot')
            rc=0
        except Exception as e:note('STOP: '+str(e));rc=1
        note('RESULT '+logpath);return rc
if __name__=='__main__':sys.exit(main())

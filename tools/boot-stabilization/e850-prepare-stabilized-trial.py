#!/usr/bin/env python3
"""Assemble separate guarded OV/DVS trial deployments; host only, never install or boot."""
import binascii, copy, hashlib, io, json, os, re, subprocess, sys, tarfile, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
LOG='e850-residual-camera-build-20261212-145942-5tm06v5j.log'
LOG_SHA='7ed4093a89b3327adf5112a897b36b829edb986952f17e814a42f0f544fe4bc1'
ZIP=LOG[:-4]+'-host-only.zip'; ZIP_SHA='420f33edcf10f898098cc4ce49d4c4b922657d9d75a29ff51c943f989d017421'
DVS_TAR='e850-dvs-profile-20261212-033608-2gbvsph9.tar.gz'; DVS_SHA='9d0d410990512dd0034bb1d3a27d7bfa4ab8222645dabcb8162e6a9b26396a04'
HELPERS={'e850-prepare-dvs-profile.py':'6fc5b98545f48839efc20670279c4dd8720422ae3dd20504161daff49fbd3aa4','e850-residual-stabilization.py':'f9ee03b653f3d2856dd7ff5e8d3fd90d0d2f6c4f9d36edfc9b2adfc5d5593353'}
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'; MASK='systemd.mask=e850-platform.service'
CAP=160*1024*1024
IDENTITIES={
 'ov5647':{'fimc-is.ko':[7640824,'1ef7971466b603c41341541fedde9fe42ef45aac33dc4157138e95a9d2311403'],'camera.dtb':[161460,'d4f762d8494c1f65bce0f64903f3768622eddfcba08662fa7848ff731adf655c'],'patch':'8126a5fb8e60537f08053788c96e1a1ddf624abf0f2408347094e2c015ff1a7b'},
 'dvs':{'fimc-is.ko':[7643880,'8a882f5c661a777cfe97e3ec118815a1a86608089605b1e010c09d9d46713aa4'],'camera.dtb':[160926,'8e0037da7d32b8a08acd5c73551e3113921819e2fea5d19041a4bdee6b8023ac'],'patch':'f57630d041d1421fa00c7ecf53c6576714698742279cdb61030300c19e7f0bf7'}}
CIS=[677840,'3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a']

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(b):return [len(b),sha(b)]
def checked(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<CAP,'Missing/unsafe input '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity mismatch '+str(p));return b
def helper(n,root=P):
    p=root/n;m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(checked(p,HELPERS[n]),str(p),'exec'),m.__dict__);return m
def record(b):
    need(sha(b)==LOG_SHA,'Latest actual build log differs');ls=b.decode().splitlines()
    need(ls[0]=='ACTUAL_RETAINED_SOURCE_AND_DT_CANDIDATES_PASS' and ls.count('BUILD_RC=0')==6 and 'OV_CIS_IMPORT_CRC_PASS 18' in ls and not any(x.startswith('STOP:') for x in ls),'Both builds not established')
    need(ls[-3]=='RESIDUAL_CAMERA_BOTH_HOST_ABI_PASS /mnt/c/Users/Public/'+ZIP+' SHA256='+ZIP_SHA and ls[-2]=='HOST_ONLY_COMPLETE; no board I/O, install, boot, frequency or voltage change' and ls[-1]=='RESULT /mnt/c/Users/Public/'+LOG,'Result boundary differs')
    out={}
    for k,v in IDENTITIES.items():
        pre='CAMERA_RESIDUAL_PROVIDER_HOST_ABI_PASS '+k+' ';rows=[l[len(pre):] for l in ls if l.startswith(pre)];need(len(rows)==1,'Provider record differs '+k);m=json.loads(rows[0]);need(m['files']['fimc-is.ko']==v['fimc-is.ko'] and m['source_patch_sha256']==v['patch'] and m['release']==REL and m['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and m['runtime']=='NOT_RUN' and (m['provider_exports'],m['provider_imports'])==(52,309),'ABI record differs '+k);out[k]=m
    return out

def safe_name(n):return not n.startswith('/') and all(x not in ('','.','..') for x in n.split('/')) and '\\' not in n
def latest(b,records):
    need(sha(b)==ZIP_SHA,'Latest provider package differs')
    expected={k+'/'+n for k in IDENTITIES for n in ('fimc-is.ko','camera.dtb')}|{'dvs/is-cis-s5krc1s.ko'}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        ns=z.namelist();need(len(ns)==len(set(ns)) and set(ns)==expected|{'manifest.json'} and all(safe_name(n) for n in ns) and sum(i.file_size for i in z.infolist())<CAP and z.testzip() is None,'Latest ZIP inventory/CRC');mf=json.loads(z.read('manifest.json'));f={n:z.read(n) for n in expected}
    need(mf['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and mf['runtime']=='NOT_RUN' and mf['variants']==records and mf['saved_profile']=='unchanged' and set(mf['files'])==expected,'Latest manifest differs')
    for k,v in IDENTITIES.items():
        for n in ('fimc-is.ko','camera.dtb'):need(identity(f[k+'/'+n])==v[n],'New member identity '+k+'/'+n)
    need(identity(f['dvs/is-cis-s5krc1s.ko'])==CIS and all(identity(f[n])==mf['files'][n] for n in f),'Latest member hash differs');return f

def old_dvs(b):
    need(sha(b)==DVS_SHA,'Previous DVS profile differs')
    expected={'boot-profile.json','startup-plan.json','startup-dvs.py','fimc-is.ko','is-cis-s5krc1s.ko','snapshot.ko','dvs.dtb'}
    with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz') as t:
        ms=t.getmembers();need(len(ms)==len(expected)+1 and set(m.name for m in ms)==expected|{'manifest.json'} and all(m.isfile() and 0<=m.size<CAP for m in ms) and sum(m.size for m in ms)<CAP,'DVS tar inventory');mf=json.load(t.extractfile('manifest.json'));f={n:t.extractfile(n).read() for n in expected}
    need(mf['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and mf['runtime']=='NOT_RUN' and set(mf['files'])==expected and all(identity(b)==mf['files'][n] for n,b in f.items()),'DVS tar manifest');need(identity(f['is-cis-s5krc1s.ko'])==CIS,'Retained DVS CIS differs');return f

def camera_properties(r,raw,k):
    _,_,n,_=r.parse_fdt(raw);sensor='/is_sensor_ov5647@36' if k=='ov5647' else '/is_sensor_s5krc1s@42';other='/is_sensor_s5krc1s@42' if k=='ov5647' else '/is_sensor_ov5647@36';sid=219 if k=='ov5647' else 42;child='/hsi2c@138C0000/'+('ov5647@36' if k=='ov5647' else 's5krc1s@10');reg=54 if k=='ov5647' else 16
    need(other not in n and n[sensor]['sensor_id']==r.cell(sid) and n[child]['reg']==r.cell(reg) and n['/exynos_is@14440000/vender']['front_sensor_id']==r.cell(sid),'Wrong sensor variant')
    need(all(n[p]['status']==b'disabled\0' for p in r.PORTS),'Inactive ports not disabled')
    # Re-run the original port/PSCI and possible-reference contract on a map
    # with only the two intentional status changes removed.
    base=copy.deepcopy(n)
    for p in r.PORTS:del base[p]['status']
    r.profile_check(base,sid)
    fields={sensor:('sensor_id','id','status','bitwidth'),sensor+'/power_seq':('use',),sensor+'/modes/mode0':('common','vc0'),child:('id','reg','compatible'),'/exynos_is@14440000/vender':('front_sensor_id',),'/is_sensor1@14410000':('id','scenario','csi_ch','status','compatible')}
    for p in r.PORTS:fields[p]=('status','reg','compatible')
    props={p.lstrip('/')+'/'+v:n[p][v].hex() for p,vs in fields.items() for v in vs}
    return {'props':props,'sensor':sensor.lstrip('/'),'other_sensor':other.lstrip('/'),'i2c_node':child.lstrip('/'),'client':'7-0036' if k=='ov5647' else '7-0010','other_client':'7-0010' if k=='ov5647' else '7-0036','other_cis':'is_cis_s5krc1s' if k=='ov5647' else 'is_cis_ov5647'}

GUARD=r'''def trial_preflight():
    # Never interfere with the previously installed OV service.
    r=subprocess.run(['systemctl','show','e850-platform.service','-p','LoadState','-p','ActiveState'],capture_output=True,text=True,timeout=10)
    need(r.returncode==0 and dict(x.split('=',1) for x in r.stdout.splitlines() if '=' in x)=={'LoadState':'masked','ActiveState':'inactive'},'Old OV service not masked/inactive')
    t=PLAN['trial_camera']
    for p,h in t['props'].items():
        need((DT/p).read_bytes().hex()==h,'Trial DT property differs '+p)
    need(not (DT/t['other_sensor']).exists(),'Wrong sensor DT present')
    need(not P('/sys/bus/i2c/devices',t['other_client']).exists() and (P('/sys/bus/i2c/devices',t['client'],'of_node')).resolve(strict=True)==DT/t['i2c_node'],'I2C client identity differs')
    need(not (MOD/t['other_cis']).exists(),'Wrong CIS already loaded')
    for port in ('14400000.is_sensor0','14420000.is_sensor2'):
        need(not P('/sys/bus/platform/devices',port).exists(),'Disabled sensor controller unexpectedly registered '+port)

'''

def adapt(d,source,k):
    s=source.decode();once=d.once
    if k=='ov5647':
        s=once(s,"args=read('/proc/cmdline');need(args==PLAN['bootargs']+(' e850.platform=1' if activate else '') or (not activate and args==PLAN['bootargs']+' e850.platform=1'),'Boot args differ')","args=read('/proc/cmdline');need(args==PLAN['bootargs'],'Trial boot args differ')")
        s=once(s,'    dt_preflight();paths=files();','    dt_preflight();trial_preflight();paths=files();')
        s=once(s,"if activate:need((HERE/'authorized').is_file() and read(HERE/'authorized')=='E850-APPROVED-COLD-TRIAL','Explicit deployment authorization absent');need(not any((MOD/v['name']).exists() for v in PLAN['modules']) and not (MOD/'e850_tmu_init_read').exists(),'Unexpected module already loaded; no replay')","need(not any((MOD/v['name']).exists() for v in PLAN['modules']) and not (MOD/'e850_tmu_init_read').exists(),'Unexpected module already loaded; no replay')\n    if activate:need((HERE/'authorized').is_file() and not (HERE/'authorized').is_symlink() and read(HERE/'authorized')=='E850-APPROVED-RESIDUAL-OV-TRIAL','Explicit OV trial approval absent')")
        s=once(s,"self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);","self.raw=P('/run/e850-residual-ov-startup.kmsg').open('xb');self.fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK);")
        s=once(s,"m=re.match(rb'^\\d+,(\\d+),\\d+,[^;\\n]+;([^\\n]*)',b);","self.raw.write(b);self.raw.flush();need(self.raw.tell()<8*1024*1024,'Kmsg size bound');m=re.match(rb'^\\d+,(\\d+),\\d+,[^;\\n]+;([^\\n]*)',b);")
        s=once(s,'def close(self):os.close(self.fd)','def close(self):os.close(self.fd);self.raw.close()')
        s=once(s,"state(True);mon.drain();npu_status();print('AUTONOMOUS_DRIVER_INIT_PASS; capture/display/acceleration/network NOT tested by this service'","state(True);trial_preflight();mon.drain();npu_status();print('RESIDUAL_OV_DRIVER_INIT_PASS; capture/display/acceleration/network NOT tested'")
        s=once(s,'AUTONOMOUS_PREFLIGHT_PASS; no module load','RESIDUAL_OV_PREFLIGHT_PASS; no module load')
    else:
        # Retain earlier DVS-specific checks, including CRC/error-stop defaults.
        s=once(s,'    dt_preflight();dvs_preflight();paths=files();','    dt_preflight();dvs_preflight();trial_preflight();paths=files();')
        s=once(s,"(HERE/'authorized').is_file() and read(HERE/'authorized')=='E850-APPROVED-DVS-TRIAL'","(HERE/'authorized').is_file() and not (HERE/'authorized').is_symlink() and read(HERE/'authorized')=='E850-APPROVED-RESIDUAL-DVS-TRIAL'")
        s=once(s,"'/run/e850-dvs-startup.kmsg'","'/run/e850-residual-dvs-startup.kmsg'")
        s=once(s,"state(True);dvs_preflight();dvs_crc_guard();mon.drain();npu_status();print('DVS_DRIVER_INIT_PASS; event capture/display/acceleration/network NOT tested'","state(True);dvs_preflight();trial_preflight();dvs_crc_guard();mon.drain();npu_status();print('RESIDUAL_DVS_DRIVER_INIT_PASS; event capture/display/acceleration/network NOT tested'")
        s=once(s,'DVS_PREFLIGHT_PASS; no module load','RESIDUAL_DVS_PREFLIGHT_PASS; no module load')
    s=once(s,'def rootpath():',GUARD+'def rootpath():');compile(s,k+' trial startup','exec');return s.encode()

def plan_for(d,r,k,old,raw,ko,source,args):
    plan=copy.deepcopy(old);sel='e850.residual_trial='+k
    need(plan['release']==REL and plan['bootargs'].split().count('maxcpus=8')==1 and not any(x.startswith('e850.residual_trial=') for x in plan['bootargs'].split()),'Old profile differs')
    need(plan['bootargs'].endswith(' '+args+((' '+MASK) if k=='dvs' else '')),'Prior bootargs differ')
    order=list(d.ORDER)
    if k=='dvs':order[order.index('is_cis_ov5647')]='is_cis_s5krc1s'
    need([v['name'] for v in plan['modules']]==order,'Prior module order differs')
    v=next(v for v in plan['modules'] if v['name']=='fimc_is');need(v['path']=='fimc-is.ko' and v['local'] is True and v['vermagic']==d.VERMAGIC,'Prior provider plan differs');v.update(bytes=len(ko),sha256=sha(ko));need(identity(ko)==IDENTITIES[k]['fimc-is.ko'],'Provider bytes differ')
    if k=='dvs':need(next(v for v in plan['modules'] if v['name']=='is_cis_s5krc1s')['sha256']==CIS[1],'DVS CIS plan differs')
    seen=set(plan['baseline'])|set(plan['builtin'])
    for v in plan['modules']:
        need(set(v['depends'])<=seen and v['name'] not in seen,'Dependency/order differs '+v['name']);seen.add(v['name'])
    plan['bootargs']+=(' '+MASK if k=='ov5647' else '')+' '+sel;plan['trial_camera']=camera_properties(r,raw,k)
    return plan,adapt(d,source,k),args+' '+MASK+' '+sel

def module_meta(d,plan,path):
    v=next(v for v in plan['modules'] if v['name']=='fimc_is')
    for key,expected in [('name','fimc_is'),('vermagic',v['vermagic']),('depends',','.join(v['depends'])),('softdep',v['softdep']),('firmware',''),('signer','')]:
        got=d.modinfo(path,key)
        if key=='depends':need(set(got.replace('-','_').split(','))==set(expected.split(',')),'Candidate hard dependencies differ')
        else:need(' '.join(got.split())==' '.join(expected.split()),'Candidate metadata differs '+key)

# Only OV has a candidate systemd unit: DVS remains manual and requires a
# physical sensor swap. No authorization marker, enable link or install code.
UNIT='''[Unit]
Description=E850-96 isolated stabilized OV5647 trial
After=local-fs.target systemd-udevd.service
ConditionKernelCommandLine=e850.residual_trial=ov5647
ConditionKernelCommandLine=systemd.mask=e850-platform.service
ConditionPathExists=/opt/e850-residual-trial/ov5647/authorized

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -I /opt/e850-residual-trial/ov5647/startup.py --activate
RemainAfterExit=yes
Restart=no
TimeoutStartSec=infinity
StandardOutput=append:/run/e850-residual-ov-startup.log
StandardError=inherit

[Install]
WantedBy=multi-user.target
'''
def encoded(o):return (json.dumps(o,sort_keys=True,indent=2)+'\n').encode()
def write_tar(path,f):
    need(all(safe_name(n) and Path(n).name!='authorized' for n in f) and 'manifest.json' not in f,'Unsafe package member')
    data=dict(f);data['manifest.json']=encoded({'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','files':{n:identity(b) for n,b in f.items()}})
    with tarfile.open(path,'x:gz',format=tarfile.USTAR_FORMAT) as t:
        for n,b in data.items():i=tarfile.TarInfo(n);i.size=len(b);i.mode=0o600;t.addfile(i,io.BytesIO(b))
    with tarfile.open(path,'r:gz') as t:need(len(t.getmembers())==len(data) and set(t.getnames())==set(data) and all(t.extractfile(n).read()==b for n,b in data.items()),'Trial package roundtrip')

def main():
    need(len(sys.argv)==1 and os.geteuid()!=0,'Ordinary WSL: python3 -I e850-prepare-stabilized-trial.py')
    fd,logpath=tempfile.mkstemp(prefix='e850-stabilized-trial-'+time.strftime('%Y%m%d-%H%M%S')+'-',suffix='.log',dir=P)
    with os.fdopen(fd,'w',encoding='utf-8',buffering=1) as f:
        def note(s):print(s,flush=True);print(s,file=f,flush=True)
        try:
            d=helper('e850-prepare-dvs-profile.py');r=helper('e850-residual-stabilization.py')
            rec=record(checked(P/LOG,LOG_SHA));new=latest(checked(P/ZIP,ZIP_SHA),rec);dv=old_dvs(checked(P/DVS_TAR,DVS_SHA));ov=d.members(checked(P/d.PACKAGE,d.PACKAGE_SHA));args=d.saved_args(checked(P/d.DEFAULT,d.DEFAULT_SHA));note('RETAINED_BOTH_PROVIDER_AND_BOOT_PROFILE_IDENTITIES_PASS')
            # Reuse actual saved Image/initramfs: validate their bytes before
            # describing any trial load. Keep the existing saved paths unchanged.
            shared=[]
            for n in ('boot/Image-r3','boot-kit/trial-initramfs.cpio.gz'):
                size,h,crc,path,addr=d.BOOT_FILES[n];b=ov[n];need(identity(b)==[size,h] and '%08x'%(binascii.crc32(b)&0xffffffff)==crc,'Shared boot identity '+n);shared.append({'target_path':path,'load_address':addr,'bytes':size,'sha256':h,'crc32':crc})
            result={};work=Path(tempfile.mkdtemp(prefix='e850-stabilized-verify-',dir=P))
            for k in IDENTITIES:
                raw=new[k+'/camera.dtb'];ko=new[k+'/fimc-is.ko'];old=json.loads((ov[d.DEPLOY+'startup-plan.json'] if k=='ov5647' else dv['startup-plan.json']));source=ov[d.DEPLOY+'startup.py'] if k=='ov5647' else dv['startup-dvs.py']
                plan,code,uboot=plan_for(d,r,k,old,raw,ko,source,args)
                # Verify effective provider metadata, rather than reusing a
                # manifest field without checking the actual newly built file.
                q=work/(k+'-fimc-is.ko');q.write_bytes(ko);module_meta(d,plan,q)
                root='profiles/'+k+'/';snap=ov[d.DEPLOY+'snapshot.ko'] if k=='ov5647' else dv['snapshot.ko'];need(len(snap)==16712 and sha(snap)==plan['snapshot_sha'],'TMU snapshot differs')
                result.update({root+'startup.py':code,root+'startup-plan.json':encoded(plan),root+'fimc-is.ko':ko,root+'snapshot.ko':snap,root+'camera.dtb':raw})
                if k=='dvs':result[root+'is-cis-s5krc1s.ko']=new['dvs/is-cis-s5krc1s.ko']
                boot={'kind':'VOLATILE_TRIAL_NOT_AUTHORIZED','sensor':k,'uboot_args':uboot,'linux_args':plan['bootargs'],'boot_files':[shared[0],{'target_path':'/boot/e850-residual-trial/'+k+'.dtb','load_address':'0x8c000000','bytes':len(raw),'sha256':sha(raw),'crc32':'%08x'%(binascii.crc32(raw)&0xffffffff)},shared[1]],'saved_environment':'unchanged; no saveenv','old_service':'must be masked in trial boot','activation':'OV candidate unit not enabled' if k=='ov5647' else 'manual only after full physical power isolation and sensor swap'}
                result[root+'boot-profile.json']=encoded(boot);note('GUARDED_TRIAL_PROFILE_READY '+k)
            result['candidate-unit/e850-residual-trial.service']=UNIT.encode();result['NOT-INSTALLED.txt']=b'Host candidate only. No authorization file, no installation or enable link. Do not boot before approved separate-path deployment, recovery and actual UART/CRC checks. DVS physical swap and strict CRC policy mandatory. Actual startup, capture, independent POWER and other hardware acceptance NOT RUN.\n'
            dst=P/(Path(logpath).stem+'.tar.gz');write_tar(dst,result);note('STABILIZED_BOTH_TRIAL_PROFILES_READY_NOT_FOR_INSTALL '+str(dst)+' SHA256='+sha(dst.read_bytes()));note('HOST_ONLY_COMPLETE; no build, board I/O, install, boot, clock or voltage change');rc=0
        except Exception as e:note('STOP: '+str(e));rc=1
        note('RESULT '+logpath);return rc
if __name__=='__main__':sys.exit(main())

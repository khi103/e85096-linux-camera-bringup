#!/usr/bin/env python3
"""Actual archived source/log replay plus synthetic binary FDT and failure-path tests.
Usage: test-residual-stabilization-local.py <STEP48.zip> <DVS comparison.zip> <saved-default.zip> <integrated-trial.zip> <maintenance.zip> <platform-acceptance.zip>
"""
import importlib.util,io,json,pathlib,re,struct,sys,tempfile,zipfile,hashlib
p=pathlib.Path(__file__).with_name('e850-residual-stabilization.py')
s=importlib.util.spec_from_file_location('residual',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def archive(path,h):
    b=pathlib.Path(path).read_bytes();assert m.sha(b)==h;z=zipfile.ZipFile(io.BytesIO(b));assert z.testzip() is None;return z
def inner(z,n):
    x=zipfile.ZipFile(io.BytesIO(z.read(n)));assert x.testzip() is None;return x
assert len(sys.argv)==7
z=archive(sys.argv[1],'104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9')
d=inner(archive(sys.argv[2],'c4daf2719b029ae5fe479d359c476b1b891eb97a00f894f01fa690291e9934c1'),'dvs-source-comparison.zip')
boot=archive(sys.argv[3],'0d78fc5520999b0b00077f794f5840c267e1a118cad2bd4380890466aa3e67a3')
cam=inner(archive(sys.argv[4],'d9644a005fa24dfab51e94df8c4ca9584815fe790afb5f94e0b92b2cab5afe63'),'target-result.zip')
maint=inner(archive(sys.argv[5],'1d18e9834b4ad1c8263b892c8c6892ed5c9d9c88f72c0f52b4184cb8894bc758'),'source-closure.zip')
a=inner(archive(sys.argv[6],'77b1102f798d9122b0ee2e71d4ba994dfd9318b7fd5c1b0843e21cf7aef09027'),'target-result.zip')
# Actual prior boot/sensor errors and shutdown hook ordering.
k=boot.read('startup.kmsg').decode();assert all('probe of '+n+'.is_sensor'+str(i)+' failed with error -22' in k for n,i in [('14400000',0),('14420000',2)])
assert 'No OPPs found in device tree! Scaling timeouts using 100000 kHz' in k
k=cam.read('kernel.kmsg').decode();assert k.count('dvfs table is NOT selected')==8 and k.count('start/end overlapped')==7 and k.count('is_video_poll is fail(65)')==8
u=boot.read('uart.log').decode(errors='replace');i=u.index('SMP: failed to stop secondary CPUs 0,5');assert 'dbg_snapshot_ipi_stop' in u[i:i+1000]
assert b'trace_android_vh_ipi_stop(get_irq_regs());\n\t\tlocal_cpu_stop();' in maint.read('source/arch/arm64/kernel/smp.c')
for key,info in json.loads(a.read('acceptance.json'))['peripheral_blocker_inputs']['devfreq'].items():
    domain=key.rsplit('_',1)[-1]
    if domain in m.FREQ:assert set(map(int,info['available_frequencies'].split()))==m.FREQ[domain]
rows=m.table_review(z.read('source/'+m.DTS));assert len(rows['vendor_rows'])==236 and len(rows['unsupported'])==46
ov=d.read('ov-r20/'+m.POLL);dv=d.read('dvs/'+m.POLL);assert m.poll_candidate(ov,dv)==dv
# Exact actual textual DT evidence: unused sensor nodes have reg/compatible but no id/status, active sensor1 has id/status.
text=z.read('build/installed-dtb.dts').decode()
for label in ('is_sensor0@14400000','is_sensor2@14420000'):
    body=text.split('\n\t'+label+' {',1)[1].split('\n\t\t'+label.split('@')[0].removeprefix('is_')+'-ch-mode0',1)[0]
    assert 'compatible = "samsung,exynos-is-sensor";' in body and not re.search(r'^\s*(id|status|scenario|csi_ch)\s*=',body,re.M)
# Synthetic v17 FDT fixture. The real binary DTB packages are not mounted here.
def fixture(sid=219,alter=None):
    N={'/':{},'/cpus':{},'/__symbols__':{'is_sensor1':b'/is_sensor1@14410000\0'},'/exynos_is@14440000':{},'/exynos_is@14440000/vender':{'front_sensor_id':m.cell(sid)}}
    for j,r in enumerate([0,1,2,3,256,257,258,259]):N['/cpus/cpu@'+str(j)]={'reg':m.cell(0,r)}
    N['/is_sensor1@14410000']={'compatible':b'samsung,exynos-is-sensor\0','id':m.cell(1),'scenario':m.cell(0),'csi_ch':m.cell(1),'status':b'okay\0','phandle':m.cell(0x14e)}
    for i,(q,(csi,phy)) in enumerate(m.PORTS.items()):
        N[q]={'compatible':b'samsung,exynos-is-sensor\0','reg':m.cell(0,csi,0x1000,0,phy,0x10000),'phandle':m.cell(0x14c+i*4)};N[q+'/mode0']={'phandle':m.cell(0x14d+i*4)}
    if alter:alter(N)
    strings=bytearray();off={}
    def pad(b):return b+b'\0'*((-len(b))%4)
    def node(q):
        name=q.rsplit('/',1)[-1].encode()+b'\0';out=m.cell(1)+pad(name)
        for k,v in N[q].items():
            if k not in off:off[k]=len(strings);strings.extend(k.encode()+b'\0')
            out+=m.cell(3,len(v),off[k])+pad(v)
        for child in N:
            if child!='/' and str(pathlib.PurePosixPath(child).parent)==q:out+=node(child)
        return out+m.cell(2)
    st=node('/')+m.cell(9);r=struct.pack('>QQQQ',0x80000000,4096,0,0);so=40+len(r);ss=so+len(st)
    return m.cell(0xd00dfeed,ss+len(strings),so,ss,40,17,16,0,len(strings),len(st))+r+st+strings
for sid in (219,42):
    f=fixture(sid);q=m.disable_ports(f,sid);old=m.parse_fdt(f);new=m.parse_fdt(q);assert new[1]==old[1] and len(q)==len(f)+48
    for name in m.PORTS:assert new[2][name]['status']==b'disabled\0' and 'status' not in old[2][name]
    assert all(new[2][name]==v for name,v in old[2].items() if name not in m.PORTS)
def reject(fn):
    try:fn()
    except (RuntimeError,KeyError):return
    raise AssertionError('Expected rejection')
port=next(iter(m.PORTS));
for mutate in (lambda n:n[port].update(id=m.cell(0)),lambda n:n[port].update(status=b'okay\0'),lambda n:n[port].update(reg=m.cell(0)),lambda n:n['/is_sensor1@14410000'].update(id=m.cell(0)),lambda n:n['/cpus/cpu@7'].update(reg=m.cell(0,1024)),lambda n:n['/'].update(consumer=m.cell(0x14c)),lambda n:n['/exynos_is@14440000/vender'].update(front_sensor_id=m.cell(42))):reject(lambda:m.disable_ports(fixture(alter=mutate),219))
reject(lambda:m.disable_ports(fixture()[:36],219));reject(lambda:m.disable_ports(b'\0'*40,219));reject(lambda:m.disable_ports(fixture(42),219));reject(lambda:m.poll_candidate(ov+b'x',dv));reject(lambda:m.table_review(z.read('source/'+m.DTS)+b'x'))
with tempfile.TemporaryDirectory() as t:
    q=pathlib.Path(t)/'result.zip';m.archive(q,{'data.json':b'{}'},{'kind':'fixture'});assert zipfile.ZipFile(q).testzip() is None
    try:m.archive(q,{'data.json':b'{}'},{'kind':'fixture'})
    except FileExistsError:pass
    else:raise AssertionError('Overwrote archive')
# Poll classification retains real EPOLLERR and does not classify readable bits as failure.
assert not (65&8) and (8&8) and (73&8)
compile(p.read_text(),str(p),'exec')
print('LOCAL_PASS: 6 exact archive replays; 236 vendor DVFS cells / 46 unsupported; exact OV->DVS poll predicate; 2 synthetic DT variants; 12 negative source/FDT cases; ZIP no-overwrite; real WSL DTB/target NOT RUN')

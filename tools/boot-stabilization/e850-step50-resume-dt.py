#!/usr/bin/env python3
"""Finish STEP50 DT-only preparation; no kernel/module build or target access."""
import hashlib, json, os, re, shutil, struct, subprocess, sys, tarfile, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BASE=Path.home()/'soc-project/linux510-out-base'
PREP=BASE/'r3-friday-prep-th2zjhwd'
SRC=PREP/'dvs-src'
DT='arch/arm64/boot/dts/exynos/board/erd/camera'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
LOG='e850-step50-friday-prepare-20261209-152410-9513cf.log'
HASHES={'recovery/Image-r3':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1','recovery/e850-storage-disabled.dtb':'1cdbe759c7e4b97f0246fd81b90d8e626d3280a93991650edf4497b0345d7a16','recovery/initramfs-r3.cpio.gz':'fc7a05a4a105503d537fde6a24389085628723ec4d298d9ec141dd2671407d2d','module-delta.tar.gz':'fb018447981ffbe4b1f0059d8b8a975f706a28ba4c5d38fbe1c5f5b7f7364566','dvs-variant/fimc-is.ko':'39381890e63fbc5419efa3b49ed8d328496f2a8c9ab384cd525766a9be11ce33','dvs-variant/is-cis-s5krc1s.ko':'3aac686f0949fcd8b046854bff4a868a5f1e6325a5420df8c29d4013e368338a'}

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def check(p,h):
    need(p.is_file() and not p.is_symlink() and hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==h,'Identity mismatch: '+str(p));return p

def run(*a,data=None,timeout=120):
    r=subprocess.run([str(x) for x in a],input=data,capture_output=True,timeout=timeout)
    need(r.returncode==0,'Command failed: '+str(a[0])+' rc='+str(r.returncode)+' '+r.stderr.decode(errors='replace')[-2400:]);return r.stdout

def fdt(raw):
    # Parse the complete node/property map, including empty nodes, plus reservation map.
    need(len(raw)>=40,'Short FDT');magic,total,off,strings,res,ver,last,cpu,ns,nb=struct.unpack_from('>10I',raw)
    need(magic==0xd00dfeed and 40<=total<=len(raw) and ver>=17 and off+nb<=total and strings+ns<=total and res>=40,'Bad FDT header')
    r=[];p=res
    while True:
        need(p+16<=total,'Bad reservation map');x=struct.unpack_from('>QQ',raw,p);p+=16
        if x==(0,0):break
        r.append(x)
    table=raw[strings:strings+ns];end=off+nb;p=off;stack=[];tree={}
    while p+4<=end:
        token=struct.unpack_from('>I',raw,p)[0];p+=4
        if token==1:
            q=raw.index(b'\0',p,end);n=raw[p:q].decode('ascii');p=(q+4)&~3
            need((not stack and n=='') or (stack and n and '/' not in n),'Bad node name');stack.append(n);path='/'.join(stack) or '/';need(path not in tree,'Duplicate node');tree[path]={}
        elif token==2:need(bool(stack),'Unbalanced FDT');stack.pop()
        elif token==3:
            need(stack and p+8<=end,'Bad property');n,q=struct.unpack_from('>II',raw,p);p+=8;need(q<ns and p+n<=end,'Bad property bounds');key=table[q:table.index(b'\0',q)].decode('ascii');d=tree['/'.join(stack) or '/'];need(key not in d,'Duplicate property');d[key]=raw[p:p+n];p=(p+n+3)&~3
        elif token==4:pass
        elif token==9:need(not stack and '/' in tree,'Unbalanced FDT end');return tree,(cpu,tuple(r))
        else:raise RuntimeError('Unknown FDT token '+str(token))
    raise RuntimeError('Missing FDT end')

def cell(n):return struct.pack('>I',n)
def string(s):return s.encode()+b'\0'
def symbol(t,k):return t['/__symbols__'][k].rstrip(b'\0').decode()
def under(path,root):return path==root or path.startswith(root+'/')
def phandle(t,n):
    d=t[n];p=d.get('phandle',d.get('linux,phandle'));need(p is not None and len(p)==4,'Missing phandle: '+n);return p

def verify(before,after):
    b,br=before;a,ar=after;need(br==ar,'Boot CPU or memory reservations changed')
    old=symbol(b,'is_sensor_ov5647');i=symbol(b,'hsi2c_2');vendor=symbol(b,'exynos_is')+'/vender';new='/is_sensor_s5krc1s@42';oldi=i+'/ov5647@36';newi=i+'/s5krc1s@10'
    need(old=='/is_sensor_ov5647@36' and oldi in b and new not in b and newi not in b,'Unexpected original camera nodes')
    need(b[vendor]['front_sensor_id']==cell(219) and a[vendor]['front_sensor_id']==cell(42),'Front sensor ID mismatch')
    need(old not in a and oldi not in a and new in a and newi in a,'Camera replacement incomplete')
    # Every unrelated node/property must be byte-identical, including clocks, CPU IDs, memory and storage.
    expected_removed={p for p in b if under(p,old) or under(p,oldi)};expected_added={p for p in a if under(p,new) or under(p,newi)}
    need(set(b)-set(a)==expected_removed and set(a)-set(b)==expected_added,'Unrelated nodes changed')
    for path in sorted(set(b)&set(a)):
        x=dict(b[path]);y=dict(a[path])
        if path==vendor:x.pop('front_sensor_id');y.pop('front_sensor_id')
        if path=='/__symbols__':
            need(x.pop('is_sensor_ov5647')==string(old) and y.pop('is_sensor_s5krc1s')==string(new),'Camera symbol mismatch')
        if x!=y:raise RuntimeError('Unrelated property change: '+path+' '+','.join(k for k in sorted(set(x)|set(y)) if x.get(k)!=y.get(k)))
    for path,key,value in [(new,'sensor_id',cell(42)),(new,'bitwidth',cell(8)),(new,'status',string('okay')),(newi,'reg',cell(16)),(newi,'compatible',string('samsung,exynos-is-cis-s5krc1s')),(newi,'id',cell(1)),(newi,'setfile',string('setA')),(new+'/power_seq','use',cell(1))]:need(a[path].get(key)==value,'DVS property mismatch: '+path+'/'+key)
    gp=phandle(a,symbol(a,'gpc0'))+cell(2)+cell(1);need(a[new+'/power_seq']['gpio_mclk']==gp,'DVS reset GPIO mismatch')
    for scenario,sid,gid in [('normal_on',0,0),('normal_off',0,1),('vision_on',1,0),('vision_off',1,1)]:
        root=new+'/power_seq/scenario_'+scenario;need(a[root]['sensor_scenario']==cell(sid) and a[root]['gpio_scenario']==cell(gid),'Power scenario mismatch')
        for path,props in a.items():
            if under(path,root) and 'gpio' in props:need(props['gpio']==gp,'Unexpected sensor GPIO '+path)
    mode=a[new+'/modes/mode0'];need(mode['common'][:8]==cell(8192)+cell(127) and mode['vc0'][:16]==cell(0)+cell(0x2a)+cell(8192)+cell(127),'RAW8 geometry mismatch')
    return len(expected_removed),len(expected_added),len(b)

def main(note):
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no arguments or sudo')
    t=check(P/LOG,'25ecfb0256f09636ec3bc3900e93635cc6bfa32fa2bcfaeb12a2aca2715da73c').read_text();need('DVS_MODULE_HOST_PASS is_cis_s5krc1s' in t and 'SMSC95XX_HOST_PASS' in t and 'No rule to make target' in t,'STEP50 result mismatch')
    for name,h in HASHES.items():check(PREP/name,h)
    previous=check(P/'e850-step50-friday-prepare.pyz','a7b50b62c89fffaad0713013f73a9214420fc681a9f132aa4d75b33de7ffff06')
    with zipfile.ZipFile(previous) as z:
        helper=types.ModuleType('step50');exec(compile(z.read('__main__.py'),'step50','exec'),helper.__dict__);manifest=json.loads(z.read('step49-source-manifest.json'))
    hp=check(P/'e850-r3-ems-candidate-build.py','36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509');h=types.ModuleType('verified_helper');h.__file__=str(hp);exec(compile(hp.read_bytes(),str(hp),'exec'),h.__dict__);helper.candidate_check(h,manifest);h.baseline(helper.check(h.W/'combined.diff',h.DIFF_SHA).read_bytes())
    for name,blob in [('s5e3830-e850-s5krc1s-camera.dtsi','c540a66ef301de218190364ebd271f9916282e9e'),('module_s5krc1s.dtsi','3c78164475e8d0802a35408cb24717a69a1972d0')]:
        p=SRC/DT/name;need(run('git','hash-object',p).decode().strip()==blob,'DVS reference mismatch: '+name);need(p.read_bytes()==(PREP/'reference/modules/s5krc1s-pablo/files'/DT/name).read_bytes(),'Local reference mismatch')
    evidence=check(P/'e850-r3-integration-20261209-134150-bf2663.zip','104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9')
    hdr='include/dt-bindings/camera/exynos_is_dt.h'
    with zipfile.ZipFile(evidence) as z:old=z.read('source/'+hdr)
    m=re.search(rb'^#define\s+SENSOR_NAME_OV5647\b.*$',old,re.M);need(m is not None and (SRC/hdr).read_bytes()==old[:m.start()]+b'#define SENSOR_NAME_S5KRC1S\t\t42\n'+old[m.start():],'DVS DT binding header differs')
    note('STEP50_EXISTING_MODULES_AND_REFERENCE_PASS; NO REBUILD')
    for tool in ('dtc','fdtput','fdtoverlay'):need(shutil.which(tool),'Missing tool: '+tool)
    out=Path(tempfile.mkdtemp(prefix='dt-resume-',dir=PREP));note('DT_PREP_DIR='+str(out));base=PREP/'recovery/e850-storage-disabled.dtb';before=fdt(base.read_bytes());b=before[0];old=symbol(b,'is_sensor_ov5647');oldi=symbol(b,'hsi2c_2')+'/ov5647@36'
    need(old=='/is_sensor_ov5647@36' and oldi in b,'Unexpected OV5647 base');removed=phandle(b,old)
    # Reject a dangling reference to the deleted sensor; do not rewrite unrelated references.
    for path,props in b.items():
        if not under(path,old) and not under(path,oldi):
            for key,value in props.items():
                if len(value)%4==0 and any(value[j:j+4]==removed for j in range(0,len(value),4)):raise RuntimeError('Old sensor phandle referenced: '+path+'/'+key)
    wrapper=out/'camera.dts';wrapper.write_text('/dts-v1/;\n/plugin/;\n#include "s5e3830-e850-s5krc1s-camera.dtsi"\n')
    pp=out/'camera.preprocessed.dts';pp.write_bytes(run(h.LLVM/'clang','-E','-nostdinc','-undef','-D__DTS__','-x','assembler-with-cpp','-I',SRC/'include','-I',SRC/DT,wrapper));overlay=out/'camera.dtbo';run('dtc','-@','-I','dts','-O','dtb','-o',overlay,pp)
    # Verify the overlay only targets expected camera wiring before merging.
    ot,_=fdt(overlay.read_bytes());fix=ot.get('/__fixups__',{});need(set(fix)=={'gpc0','gpc1','l32_reg','hsi2c_2','is_sensor1','exynos_is'},'Unexpected overlay external symbols: '+','.join(sorted(fix)))
    work=out/'base-copy.dtb';shutil.copy2(base,work);run('fdtput','-r',work,old);run('fdtput','-r',work,oldi);run('fdtput','-d',work,'/__symbols__','is_sensor_ov5647')
    result=out/'e850-dvs-storage-disabled-CANDIDATE.dtb';run('fdtoverlay','-i',work,'-o',result,overlay);counts=verify(before,fdt(result.read_bytes()));note('DT_CAMERA_ONLY_DELTA_PASS removed=%d added=%d baseline_nodes=%d'%counts)
    (out/'candidate.dts').write_bytes(run('dtc','-I','dtb','-O','dts',result));package=out/'dvs-delta.tar.gz'
    members=[PREP/'dvs-variant/fimc-is.ko',PREP/'dvs-variant/is-cis-s5krc1s.ko',result]
    with tarfile.open(package,'x:gz',format=tarfile.USTAR_FORMAT) as tar:
        for p in members:tar.add(p,arcname=p.name,recursive=False)
    with tarfile.open(package,'r:gz') as tar:need(tar.getnames()==[p.name for p in members] and all(sha(tar.extractfile(p.name).read())==sha(p.read_bytes()) for p in members),'DVS archive roundtrip failed')
    for p in [result,package]:note('ARTIFACT '+p.name+' bytes='+str(p.stat().st_size)+' SHA256='+sha(p.read_bytes()))
    for name,v in HASHES.items():check(PREP/name,v)
    helper.candidate_check(h,manifest);h.baseline(helper.check(h.W/'combined.diff',h.DIFF_SHA).read_bytes())
    note('STEP50_DT_HOST_PASS; both sensor variants prepared; NO BOARD ACCESS, NO DEPLOYMENT; runtime HOLD')

if __name__=='__main__':
    path=P/('e850-step50-resume-dt-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('x',encoding='utf-8') as log:
        def note(s):print('[HOST] '+s,flush=True);log.write('[HOST] '+s+'\n');log.flush()
        try:main(note)
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e)+'; preserve artifacts, no retry');sys.exit(1)
        finally:note('UPLOAD ONLY: '+str(path))

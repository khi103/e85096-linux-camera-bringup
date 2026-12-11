#!/usr/bin/env python3
"""Host-only isolated SMSC PHY + SMSC95XX build against retained r3 ABI. No board I/O."""
import hashlib, os, re, shutil, signal, subprocess, sys, tempfile, time, zipfile
from pathlib import Path

P=Path('/mnt/c/Users/Public')
BASE=Path.home()/'soc-project/linux510-out-base'
S=BASE/'r3-regdb-6eyv3jp4/vendor-src'; OLD=S.parent/'build'
LLVM=Path.home()/'soc-project/toolchains/clang-r450784e/bin'
HEAD='3b6b9ca5103485746684be1921bc01c0c04c8420'
DIFF='60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'
PRIOR='e850-maintenance-20261212-023014-566090.zip'
PRIOR_SHA='1d18e9834b4ad1c8263b892c8c6892ed5c9d9c88f72c0f52b4184cb8894bc758'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
VERMAGIC=REL+' SMP preempt mod_unload modversions aarch64'
HASHES={'.config':'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777','Module.symvers':'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6','include/config/kernel.release':'a930537968fdc9287f887c23d1a3183aa98a86319d4e0333e2640b4b315162d3','arch/arm64/boot/Image':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'}
FLAGS=['ARCH=arm64','LLVM=1','LLVM_IAS=1','CROSS_COMPILE=aarch64-linux-gnu-','CROSS_COMPILE_COMPAT=arm-linux-gnueabi-','CROSS_COMPILE_ARM32=arm-linux-gnueabi-','TARGET_SOC=s5e3830','KCFLAGS=-D__ANDROID_COMMON_KERNEL__']
DRIVER='drivers/net/usb'
PHY='drivers/net/phy'
MODULES={'SMSC_PHY':'smsc','USB_NET_SMSC95XX':'smsc95xx'}
SOURCES=(PHY+'/smsc.c',DRIVER+'/smsc95xx.c',DRIVER+'/smsc95xx.h')
FAIL_LOG='e850-ethernet-build-20261212-024912-3jtv08yw.log'
FAIL_SHA='76530a56b7e3fc57afce1e3cb2917b1c8e11f24b4c3df080e5c6defc84325c25'

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def run(*args,env=None,data=None,timeout=180):
    r=subprocess.run([str(a) for a in args],env=env,input=data,capture_output=True,timeout=timeout)
    need(r.returncode==0,'RC '+str(r.returncode)+' '+str(args[0])+': '+r.stderr.decode(errors='replace')[-2000:]);return r.stdout

def git(src,*args,data=None):
    return run('git','-C',src,*args,data=data,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),timeout=900)

def config(raw):
    a={}
    for line in raw.decode().splitlines():
        if line.startswith('CONFIG_') and '=' in line:
            k,v=line.split('=',1);a[k]=v
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):a[line[2:-11]]='n'
    return a

def validate_config(a):
    for key in ('MODULES','MODVERSIONS','USB','USB_NET_DRIVERS','USB_USBNET','MII','PHYLIB','MDIO_BUS','CRC32','CRC16','BITREVERSE'):
        need(a.get('CONFIG_'+key)=='y','Baseline dependency not built in: '+key)
    for key in MODULES:need(a.get('CONFIG_'+key)=='n','Baseline config differs: '+key)

def prior(p):
    need(p.is_file() and digest(p)==PRIOR_SHA,'Maintenance archive identity mismatch')
    with zipfile.ZipFile(p) as z:
        need(z.testzip() is None,'Maintenance ZIP CRC')
        s=z.read('session.log').decode()
        need('RTC_LIVE_SYNC_PASS; retention across POWER NOT TESTED' in s and s.rstrip().endswith('[HOST] RTC_LIVE_READBACK_PASS; no reboot or boot change'),'Prior maintenance not complete')

def check_baseline():
    need(git(S,'rev-parse','HEAD').decode().strip()==HEAD,'Baseline HEAD changed')
    d=git(S,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')
    need(hashlib.sha256(d).hexdigest()==DIFF and not git(S,'ls-files','--others','--exclude-standard').strip(),'Baseline source delta changed')
    for n,h in HASHES.items():need(digest(OLD/n)==h,'Baseline artifact changed: '+n)
    validate_config(config((OLD/'.config').read_bytes()));return d

def failure(p):
    need(p.is_file() and digest(p)==FAIL_SHA,'Prior STOP log identity mismatch')
    need(p.read_text().splitlines()==['MAINTENANCE_AND_BASELINE_IDENTITY_PASS','STOP: Selected dependency not built in: SMSC_PHY','RESULT '+str(P/FAIL_LOG)],'Unexpected prior STOP')

def candidate_config(raw):
    a=config(raw);validate_config(a);s=raw.decode()
    for key in MODULES:
        old='# CONFIG_'+key+' is not set';need(s.splitlines().count(old)==1,'Missing exact config line: '+key)
        s=re.sub(r'(?m)^'+re.escape(old)+r'$', 'CONFIG_'+key+'=m',s)
    check_candidate(raw,s.encode());return s.encode()

def check_candidate(old,new):
    a,b=config(old),config(new);validate_config(a)
    expected=dict(a,**{'CONFIG_'+k:'m' for k in MODULES})
    need(b==expected,'Candidate configuration has unexpected changes: '+str(sorted(k for k in a.keys()|b.keys() if b.get(k)!=expected.get(k))))

def source_contract(tree,a):
    validate_config(a)
    effective=dict(a,**{'CONFIG_'+k:'m' for k in MODULES})
    for directory,key in ((PHY,'SMSC_PHY'),(DRIVER,'USB_NET_SMSC95XX')):
        k=(tree/directory/'Kconfig').read_text();m=(tree/directory/'Makefile').read_text()
        blocks=re.findall(r'(?ms)^(?:menu)?config '+key+r'[ \t]*\n(.*?)(?=^(?:menu)?config |^endmenu\b|^endif\b|^menu |\Z)',k)
        need(len(blocks)==1,'Kconfig block missing/ambiguous: '+key)
        # Read directives before help text, never treat help examples as dependencies.
        block=re.split(r'(?m)^\s*(?:help|---help---)[ \t]*$',blocks[0],maxsplit=1)[0]
        need(re.search(r'(?m)^\s*tristate\b',block),'Not a tristate driver: '+key)
        deps=re.findall(r'(?m)^\s*depends on[ \t]+(.+)$',block)
        if key=='USB_NET_SMSC95XX':need('USB_USBNET' in deps,'SMSC95XX USB_USBNET dependency changed')
        for dep in deps:
            need(re.fullmatch(r'[A-Z0-9_]+',dep) and effective.get('CONFIG_'+dep) in ('y','m'),'Unreviewed dependency: '+key+' '+dep)
        selections=re.findall(r'(?m)^\s*select[ \t]+(.+)$',block)
        if key=='USB_NET_SMSC95XX':need('SMSC_PHY' in selections,'SMSC_PHY select not found')
        for dep in selections:
            need(re.fullmatch(r'[A-Z0-9_]+',dep) and (a.get('CONFIG_'+dep)=='y' or dep in MODULES),'Unreviewed selected dependency: '+key+' '+dep)
        need(re.search(r'(?m)^obj-\$\(CONFIG_'+key+r'\)[ \t]*\+=[ \t]*'+MODULES[key]+r'\.o[ \t]*$',m),'Kbuild rule changed: '+key)
    for n in SOURCES:
        p=tree/n;need(p.is_file() and not p.is_symlink() and git(tree,'ls-files','--',n).decode().strip()==n,'Missing tracked driver source: '+n)
    return SOURCES

def export_map(raw,external=False):
    exp={}
    for l in raw.decode().splitlines():
        f=l.split();need(len(f)>=4 and re.fullmatch(r'0x[0-9a-fA-F]+',f[0]),'Malformed export table');need(f[1] not in exp,'Duplicate exported symbol: '+f[1])
        owner=Path(f[2]).name if external else f[2]
        if external:need(owner in MODULES.values(),'Unexpected external export owner: '+owner)
        exp[f[1]]=(int(f[0],16),owner)
    return exp

def imports(raw,baseline,extra,name,depends):
    exp=export_map(baseline);new=export_map(extra,True)
    need(not exp.keys() & new.keys(),'New exports collide with retained kernel')
    seen={};required=set()
    for l in raw.decode().splitlines():
        f=l.split();need(len(f)==2 and re.fullmatch(r'0x[0-9a-fA-F]+',f[0]),'Malformed module import');need(f[1] not in seen,'Duplicate module import');seen[f[1]]=int(f[0],16)
        entry=exp.get(f[1]) or new.get(f[1]);need(entry is not None and entry[0]==seen[f[1]],'Module import CRC mismatch: '+f[1])
        if f[1] in new:
            need(entry[1]!=name,'Self import: '+f[1]);required.add(entry[1])
        else:need(entry[1]=='vmlinux','Unexpected retained module dependency: '+entry[1])
    need('module_layout' in seen and len(seen)>1,'Missing module_layout/imports')
    need(required==set(filter(None,depends.split(','))),'Module dependency metadata mismatch')
    need(name!='smsc' or not required,'PHY-first ordering invalid')
    return len(seen)

def build(cmd,env,log,note):
    note('BUILD '+repr(cmd))
    with log.open('ab') as f:
        p=subprocess.Popen(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        try:rc=p.wait(timeout=1800)
        finally:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=15)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
    note('BUILD_RC='+str(rc));need(rc==0,'Build failed; retained '+str(log))

def main():
    if len(sys.argv)!=1:raise SystemExit('Usage: python3 -I e850-ethernet-pair-build.py')
    need(os.geteuid()!=0,'Run in ordinary WSL, not sudo')
    fd,name=tempfile.mkstemp(prefix='e850-ethernet-pair-build-'+time.strftime('%Y%m%d-%H%M%S')+'-',suffix='.log',dir=P)
    with os.fdopen(fd,'w',encoding='utf-8',buffering=1) as f:
        def note(s):print(s,flush=True);print(s,file=f,flush=True)
        try:
            prior(P/PRIOR);failure(P/FAIL_LOG);delta=check_baseline();note('MAINTENANCE_AND_BASELINE_IDENTITY_PASS')
            env=dict(os.environ,PATH=str(LLVM)+':'+os.environ['PATH'])
            for k in tuple(env):
                if k.startswith(('KBUILD_','KCONFIG_')) or k in ('MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','ARCH','CROSS_COMPILE','LLVM','LLVM_IAS'):env.pop(k,None)
            for k in ('make','git','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):need(shutil.which(k,path=env['PATH']) is not None,'Missing tool '+k)
            need('r450784e' in run(LLVM/'clang','--version',env=env).decode() and '14.0.7' in run(LLVM/'ld.lld','--version',env=env).decode(),'Toolchain identity mismatch')
            need(shutil.disk_usage(BASE).free>=12*1024**3,'Need 12 GiB free for isolated source/prepare')
            original_config=(OLD/'.config').read_bytes();cfg=config(original_config)
            source_contract(S,cfg);note('SMSC_PHY_AND_SMSC95XX_SOURCE_CONTRACT_PASS')
            work=Path(tempfile.mkdtemp(prefix='r3-ethernet-pair-',dir=BASE));tree=work/'vendor-src';out=work/'build';ext=work/'ethernet';out.mkdir();ext.mkdir();note('WORK '+str(work))
            git(S,'worktree','add','--detach',tree,HEAD);git(tree,'apply','--index','-',data=delta)
            for n in source_contract(tree,cfg):
                a=tree/n;need(digest(a)==digest(S/n),'Driver differs from verified baseline');shutil.copyfile(a,ext/a.name);note('SOURCE '+n+' '+digest(a))
            (out/'.config').write_bytes(candidate_config(original_config));(ext/'Makefile').write_text('obj-m := smsc.o smsc95xx.o\n')
            cmd=['make','-C',str(tree),'O='+str(out),*FLAGS];lf=work/'build.log'
            build(cmd+['olddefconfig'],env,lf,note)
            check_candidate(original_config,(out/'.config').read_bytes());note('CANDIDATE_ONLY_TWO_CONFIG_CHANGES_PASS')
            build(cmd+['-j2','modules_prepare'],env,lf,note)
            check_candidate(original_config,(out/'.config').read_bytes());need(digest(out/'include/config/kernel.release')==HASHES['include/config/kernel.release'],'Prepared release mismatch')
            shutil.copyfile(OLD/'Module.symvers',out/'Module.symvers')
            build(cmd+['M='+str(ext),'-j2','modules'],env,lf,note)
            check_candidate(original_config,(out/'.config').read_bytes())
            for n in ('Module.symvers','include/config/kernel.release'):need(digest(out/n)==HASHES[n],'Postbuild metadata mismatch: '+n)
            sym=ext/'Module.symvers';need(sym.is_file(),'Missing external export table');extra=sym.read_bytes();base=(OLD/'Module.symvers').read_bytes()
            for name in ('smsc','smsc95xx'):
                ko=ext/(name+'.ko');need(ko.is_file() and not ko.is_symlink(),'Missing module: '+name)
                def info(k):return run('modinfo','-F',k,ko,env=env).decode().strip()
                need(info('name')==name and info('vermagic')==VERMAGIC,'Module metadata mismatch: '+name)
                need(not info('firmware'),'Unexpected firmware dependency: '+name)
                # A softdep is acceptable only if it explicitly names the PHY in MAC pre-order.
                soft=info('softdep');need(not soft or (name=='smsc95xx' and soft=='pre: smsc'),'Unexpected softdep: '+name+' '+soft)
                alias=info('alias');need((any(l.startswith('mdio:') for l in alias.splitlines()) if name=='smsc' else any(l.upper().startswith('USB:V0424PEC00') for l in alias.splitlines())),'Expected device alias missing: '+name)
                header=run(LLVM/'llvm-readelf','-h',ko,env=env).decode();need('AArch64' in header and 'REL (Relocatable file)' in header,'Unexpected ELF type: '+name)
                deps=info('depends');n=imports(run('modprobe','--dump-modversions',ko,env=env),base,extra,name,deps);note(name.upper()+'_IMPORT_CRC_PASS '+str(n)+' depends='+repr(deps))
                note('MODULE '+name+' '+str(ko)+' '+str(ko.stat().st_size)+' '+digest(ko));note('SIGNER '+name+' '+repr(info('signer')))
            check_baseline();note('SMSC_PHY_AND_SMSC95XX_HOST_BUILD_ABI_PASS; HOST_ONLY_NOT_FOR_INSTALL; no board I/O')
        except Exception as e:
            if 'lf' in locals() and lf.is_file():
                with lf.open('rb') as t:
                    t.seek(max(0,lf.stat().st_size-12000));note('BUILD_LOG_TAIL\n'+t.read().decode(errors='replace'))
            note('STOP: '+str(e));note('RESULT '+name);return 1
        note('RESULT '+name);return 0

if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""STEP47-E: isolated host build of the reviewed EMS mask candidate; never load."""
import hashlib, os, re, shutil, signal, subprocess, sys, tempfile, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
BASE=Path.home()/'soc-project/linux510-out-base'
W=BASE/'r3-regdb-6eyv3jp4'; S=W/'vendor-src'; OLD=W/'build'
LLVM=Path.home()/'soc-project/toolchains/clang-r450784e/bin'
PRIOR='e850-r3-ems-runtime-audit-20261209-103150-a319c9.log'
PRIOR_SHA='24639e28d18e6a5267d82609a20ebcae955734eb6e3d6ed10d21bb1301005ab8'
PATCH='e850-r3-ems-mask-candidate-20261209-102421-38ce82.patch'
PATCH_SHA='8f3a0b88ab46df020eb6205cb8940cf16eb82e4275dae11ecce33458f10cc0ca'
HEAD='3b6b9ca5103485746684be1921bc01c0c04c8420'
DIFF_SHA='60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'
DYNAMIC='kernel/sched/ems/ecs_dynamic.c'
KO='kernel/sched/ems/ems.ko'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
VERMAGIC=REL+' SMP preempt mod_unload modversions aarch64'
BASE_HASHES={'.config':'ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777','Module.symvers':'cc7dac67bef9edc0346dbafb8f5d5deb1f7290001849174e50dcca4180edc9e6','include/config/kernel.release':'a930537968fdc9287f887c23d1a3183aa98a86319d4e0333e2640b4b315162d3','arch/arm64/boot/Image':'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1',KO:'58895b5320b9e04a22d742f9df3b2216270ba5efc1ae5d30694c48c07c52fc6b','build-r3-fixed.sh':'5c084deb0fc27a6d5c67cc72b78370e9d719188d3c12b100be11dc3df468b793'}
FLAGS=['ARCH=arm64','LLVM=1','LLVM_IAS=1','CROSS_COMPILE=aarch64-linux-gnu-','CROSS_COMPILE_COMPAT=arm-linux-gnueabi-','CROSS_COMPILE_ARM32=arm-linux-gnueabi-','TARGET_SOC=s5e3830','KCFLAGS=-D__ANDROID_COMMON_KERNEL__']


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def sha(b): return hashlib.sha256(b).hexdigest()


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def checked(p,h):
    b=p.read_bytes();need(sha(b)==h,'Identity mismatch: '+p.name);return b


def prior_ok(t):
    ls=t.splitlines();rc=re.findall(r'(?m)^\[HOST\] E850_RES_[0-9a-f]{10} (\d+)$',t)
    required=['[HOST] EMS_BASELINE_AND_CANDIDATE_IDENTITY_PASS','[HOST] HOST_AMU_PREREQUISITE_EVIDENCE_COMPLETE','[HOST] EMS_UNBOUND','[HOST] UARCH_MLT_ABSENT','[HOST] EMS_RUNTIME_READ_ONLY_COMPLETE','[HOST] RC=0','[HOST] STEP47D_EMS_RUNTIME_AUDIT_COMPLETE; evidence only; no build, module load, mount or reboot']
    return (len(rc)==70 and set(rc)=={'0'} and all(x in ls for x in required)
            and ls.count('[HOST] RAM_STAGE_GUARD_PASS')==2
            and ls.count('[HOST] 0x00000000410fd051')==8
            and not any(x.startswith(('[HOST] STOP:', '[HOST] FAILED_PHASE=', '[HOST] ACM_STOP:')) for x in ls))


def run(*args,data=None,env=None,timeout=180):
    p=subprocess.run([str(a) for a in args],input=data,capture_output=True,timeout=timeout,env=env)
    need(p.returncode==0,'Command failed rc='+str(p.returncode)+' '+str(args[0])+': '+p.stderr.decode(errors='replace')[-2000:]);return p.stdout


def git(src,*args,data=None):
    return run('git','-C',src,*args,data=data,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0'),timeout=900)


def config(raw):
    result={}
    for x in raw.decode().splitlines():
        if x.startswith('CONFIG_') and '=' in x:
            k,v=x.split('=',1);result[k]=v
        elif x.startswith('# CONFIG_') and x.endswith(' is not set'):result[x[2:-11]]='n'
    return result


def baseline(diff):
    need(git(S,'rev-parse','HEAD').decode().strip()==HEAD,'Original source HEAD changed')
    need(git(S,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff and not git(S,'ls-files','--others','--exclude-standard').strip(),'Original source delta changed')
    for n,h in BASE_HASHES.items():need(digest(OLD/n)==h,'Original build identity changed: '+n)


def versions(raw):
    result={}
    for line in raw.decode().splitlines():
        f=line.split();need(len(f)==2 and re.fullmatch(r'0x[0-9a-fA-F]+',f[0]),'Malformed module version output')
        need(f[1] not in result,'Duplicate module import');result[f[1]]=int(f[0],16)
    need('module_layout' in result,'Missing module_layout version');return result


def symvers(raw):
    rows=[]
    for line in raw.decode().splitlines():
        f=line.split();need(len(f)>=4 and re.fullmatch(r'0x[0-9a-fA-F]+',f[0]),'Malformed Module.symvers entry');rows.append(tuple(f))
    need(rows and len(rows)==len(set(rows)),'Empty or duplicate Module.symvers');return sorted(rows)


def module_check(old,new,env,note):
    need(new.is_file() and not new.is_symlink() and digest(old)!=digest(new),'No distinct EMS module output')
    for key in ('name','vermagic','depends','softdep','firmware','signer','sig_id','sig_key','sig_hashalgo'):
        a=run('modinfo','-F',key,old,env=env).decode().strip();b=run('modinfo','-F',key,new,env=env).decode().strip()
        need(a==b,'Module metadata differs: '+key);note('MODULE_FIELD_MATCH '+key+'='+a)
        if key=='name':need(a=='ems','Module name mismatch')
        if key=='vermagic':need(a==VERMAGIC,'Unexpected vermagic')
    a=versions(run('modprobe','--dump-modversions',old,env=env));b=versions(run('modprobe','--dump-modversions',new,env=env));need(a==b,'Module import versions differ')
    note('EMS_IMPORT_VERSIONS_MATCH count='+str(len(a)))
    header=run(LLVM/'llvm-readelf','-h',new,env=env).decode();need('AArch64' in header and 'REL (Relocatable file)' in header,'Unexpected ELF type')
    for p in (old,new):
        ns=run(LLVM/'llvm-nm','--defined-only',p,env=env).decode().splitlines();need(not any(re.search(r'\b(?:mhdvfs|mhdvfs_init|this_cpu_uarch_info_update)$',x) for x in ns),'Unexpected compiled MHDVFS path')
    note('EMS_AARCH64_ELF_AND_MHDVFS_SYMBOL_CHECK_PASS')


def make_build(src,out,env,note):
    command=['make','-C',str(src),'O='+str(out),*FLAGS]
    with (out/'build.log').open('xb') as f:
        for target in (['olddefconfig'],['-j2','Image','modules']):
            note('BUILD_TARGETS '+repr(target))
            p=subprocess.Popen(command+target,stdout=f,stderr=subprocess.STDOUT,env=env,start_new_session=True)
            try:rc=p.wait(timeout=10800)
            finally:
                if p.poll() is None:
                    os.killpg(p.pid,signal.SIGTERM)
                    try:p.wait(timeout=15)
                    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
            if rc!=0:
                with (out/'build.log').open('rb') as t:t.seek(max(0,(out/'build.log').stat().st_size-16000));note(t.read().decode(errors='replace'))
                raise RuntimeError('Build failed rc='+str(rc)+'; private full build.log retained')
            need(digest(out/'.config')==BASE_HASHES['.config'],'Candidate config changed; stop')
    with (out/'build.log').open('rb') as t:t.seek(max(0,(out/'build.log').stat().st_size-5000));note(t.read().decode(errors='replace'))


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-ems-candidate-build-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('x',encoding='utf-8') as log:
        def note(s):print('[HOST] '+s,flush=True);log.write('[HOST] '+s+'\n');log.flush()
        try:
            note('LOG: '+str(path));need(prior_ok(checked(P/PRIOR,PRIOR_SHA).decode(errors='replace')),'STEP47-D evidence mismatch')
            diff=checked(W/'combined.diff',DIFF_SHA);baseline(diff)
            patch=checked(P/PATCH,PATCH_SHA);need(len(patch)==854,'Candidate patch length mismatch')
            helper=P/'e850-r3-ems-preflight.py';c=types.ModuleType('preflight');c.__file__=str(helper);exec(compile(checked(helper,'3e3dec5df706c8386bfea5c95011df2a734d710df9cf8fd55974bc7b9d115138'),str(helper),'exec'),c.__dict__)
            raw=checked(S/DYNAMIC,c.DYNAMIC_SHA);need(c.candidate(raw)==patch,'Candidate does not match reviewed source')
            cfg=config((OLD/'.config').read_bytes());need(cfg.get('CONFIG_SCHED_EMS')=='m' and cfg.get('CONFIG_MODVERSIONS')=='y','Unexpected EMS build config')
            for k in ('CONFIG_MHDVFS','CONFIG_CPU_IDLE_GOV_HALO'):
                note(k+'='+cfg.get(k,'absent'));need(cfg.get(k,'n')=='n','Additional compiled feature needs review: '+k)
            need(shutil.disk_usage(BASE).free>=24*1024**3,'Need >=24 GiB free on WSL build filesystem')
            env=dict(os.environ,PATH=str(LLVM)+':'+os.environ['PATH']);env.pop('KCONFIG_CONFIG',None)
            # Avoid external build overrides; use the verified flags and original config.
            for k in ('KBUILD_OUTPUT','KBUILD_SRC','KBUILD_EXTMOD','KBUILD_KCONFIG','KBUILD_EXTRA_SYMBOLS','KBUILD_MODPOST_WARN','KBUILD_MODPOST_NOFINAL','KBUILD_NOCMDDEP','MAKEFLAGS','MFLAGS','MAKEOVERRIDES','AMIGO_VER','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','KBUILD_SIGN_PIN','KBUILD_BUILD_VERSION','KBUILD_BUILD_TIMESTAMP','KBUILD_BUILD_USER','KBUILD_BUILD_HOST'):
                env.pop(k,None)
            for t in ('make','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc','git'):
                need(shutil.which(t,path=env['PATH']) is not None,'Missing tool: '+t)
            for t in ('clang','ld.lld','llvm-readelf','llvm-nm'):need((LLVM/t).is_file(),'Missing tool: '+t)
            note(run(LLVM/'clang','--version',env=env).decode().splitlines()[0]);need('r450784e' in run(LLVM/'clang','--version',env=env).decode(),'Compiler identity mismatch')
            need('14.0.7' in run(LLVM/'ld.lld','--version',env=env).decode(),'Linker identity mismatch')
            note('EMS_CANDIDATE_BUILD_PREFLIGHT_PASS')
            need(input('Build in a NEW WSL source/output directory only (no board I/O). Type BUILD-EMS: ')=='BUILD-EMS','Not approved')
            work=Path(tempfile.mkdtemp(prefix='r3-ems-mask-',dir=BASE));src=work/'vendor-src';out=work/'build';out.mkdir();note('CANDIDATE_DIR='+str(work))
            git(S,'worktree','add','--detach',src,HEAD)
            git(src,'apply','--index','-',data=diff)
            need(git(src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff and not git(src,'diff','--name-only').strip() and not git(src,'ls-files','--others','--exclude-standard').strip(),'Reconstructed baseline source differs')
            checked(src/DYNAMIC,c.DYNAMIC_SHA);git(src,'apply','--check','-',data=patch);git(src,'apply','-',data=patch)
            need(git(src,'diff','--name-only').decode().splitlines()==[DYNAMIC],'Unexpected candidate source delta')
            # Keep exact patch plus actual resulting diff private with the candidate.
            (work/'candidate.patch').write_bytes(patch);(work/'combined-candidate.diff').write_bytes(git(src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD'))
            note('EMS_PATCH_APPLIED_IN_ISOLATED_TREE SHA256='+digest(src/DYNAMIC))
            shutil.copyfile(OLD/'.config',out/'.config');make_build(src,out,env,note)
            need((out/'include/config/kernel.release').read_text().strip()==REL,'Candidate release differs')
            need(symvers((out/'Module.symvers').read_bytes())==symvers((OLD/'Module.symvers').read_bytes()),'Kernel exported symbol versions differ')
            note('KERNEL_SYMVERS_MATCH; complete normalized entries')
            need(git(src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==(work/'combined-candidate.diff').read_bytes(),'Candidate source changed during build')
            module_check(OLD/KO,out/KO,env,note);baseline(diff)
            note('ORIGINAL_R3_UNCHANGED')
            for n in ('.config','Module.symvers','include/config/kernel.release','arch/arm64/boot/Image',KO):note('CANDIDATE_FILE '+n+' bytes='+str((out/n).stat().st_size)+' SHA256='+digest(out/n))
            note('STEP47E_EMS_CANDIDATE_HOST_PASS; module not transferred or loaded; candidate Image not for installation')
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e)+'; preserve candidate directory, no retry');return 1
        finally:note('UPLOAD ONLY: '+str(path)+'; keep patches, binaries and full build log private')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

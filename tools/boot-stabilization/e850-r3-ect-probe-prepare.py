#!/usr/bin/env python3
"""STEP47-I: prepare bounded ECT reader and unapplied EMS index fix; host only."""
import difflib, hashlib, os, re, shutil, signal, subprocess, sys, tempfile, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
LOG='e850-r3-ect-ems-init-audit-20261209-131328-3f0ef1.log'
LOG_SHA='a4c6652d8114bb228b37253ff1485abc90036c4751949ee106c7b1504152406f'
ENERGY='kernel/sched/ems/energy_table.c'
ENERGY_SHA='35dabb88637e6b600a48d4e571a734781bc12f7cb8b144502726d4532ddf65ce'
HDR='include/soc/samsung/ect_parser.h'
HDR_SHA='4e7498e02c5885b74348b70daab4e1019ffe4ff48ae114f330870ccc64ee042d'
MODULE='e850_ect_inspect'
C=r'''#include <linux/module.h>
#include <linux/init.h>
#include <linux/errno.h>
#include <linux/uaccess.h>
#include <soc/samsung/ect_parser.h>

/* Read only already-parsed ECT objects. No MMIO, IPC, or policy changes. */
static int __init inspect_ect(void)
{
    const void *block = ect_get_block(BLOCK_AP_THERMAL);
    struct ect_ap_thermal_header h;
    struct ect_ap_thermal_function f;
    struct ect_ap_thermal_range r;
    char name[33];
    int i, j, k, total = 0;

    pr_info("E850_ECT_BEGIN\n");
    pr_info("E850_ECT_BLOCKS dvfs=%d asv=%d gen_param=%d pidtm=%d\n",
        !!ect_get_block(BLOCK_DVFS), !!ect_get_block(BLOCK_ASV),
        !!ect_get_block(BLOCK_GEN_PARAM), !!ect_get_block(BLOCK_PIDTM));
    if (!block) {
        pr_info("E850_ECT_AP_THERMAL_ABSENT\n");
        pr_info("E850_ECT_END\n");
        return 0;
    }
    if (copy_from_kernel_nofault(&h, block, sizeof(h)))
        goto invalid;
    if (!h.function_list || h.num_of_function <= 0 || h.num_of_function > 16)
        goto invalid;
    pr_info("E850_ECT_FUNCTIONS %u\n", (unsigned int)h.num_of_function);
    for (i = 0; i < h.num_of_function; i++) {
        if (copy_from_kernel_nofault(&f, &h.function_list[i], sizeof(f)))
            goto invalid;
        if (!f.function_name || !f.range_list || f.num_of_range <= 0 ||
            f.num_of_range > 32 || total + f.num_of_range > 128)
            goto invalid;
        for (k = 0; k < sizeof(name); k++) {
            if (copy_from_kernel_nofault(&name[k], f.function_name + k, 1))
                goto invalid;
            if (!name[k])
                break;
            if (name[k] < 32 || name[k] > 126)
                goto invalid;
        }
        if (!k || k == sizeof(name))
            goto invalid;
        pr_info("E850_ECT_FUNCTION %d name=%s ranges=%u\n", i, name,
                (unsigned int)f.num_of_range);
        for (j = 0; j < f.num_of_range; j++) {
            if (copy_from_kernel_nofault(&r, &f.range_list[j], sizeof(r)))
                goto invalid;
            pr_info("E850_ECT_RANGE %d %d lower=%d upper=%d max_freq=%u sw_trip=%u flag=%u\n",
                i, j, (int)r.lower_bound_temperature, (int)r.upper_bound_temperature,
                (unsigned int)r.max_frequency, (unsigned int)r.sw_trip, (unsigned int)r.flag);
        }
        total += f.num_of_range;
    }
    pr_info("E850_ECT_END ranges=%d\n", total);
    return 0;
invalid:
    pr_err("E850_ECT_INVALID_OR_OUTSIDE_BOUND\n");
    return -EINVAL;
}
static void __exit inspect_exit(void) { }
module_init(inspect_ect);
module_exit(inspect_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Bounded read-only E850 ECT AP thermal metadata inspection");
'''


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def checked(p,h):
    raw=p.read_bytes();need(sha(raw)==h,'Identity mismatch: '+p.name);return raw


def load(name,h):
    p=P/name;raw=checked(p,h);m=types.ModuleType(name.replace('-','_'));m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m


def prior_ok(t):
    lines=t.splitlines();rc=re.findall(r'(?m)^\[HOST\] E850_RES_[0-9a-f]{10} (\d+)$',t)
    required=['ECT_EMS_INIT_SOURCE_EVIDENCE_COMPLETE','INIT_CROSSREF_COUNT 20','ECT_DEBUGFS_RO','ECT_HEADER_BEGIN','\t[SIGN] : PARA','\t[VERSION] : 000e','\t[TOTAL SIZE] : 15584','\t[NUM OF HEADER] : 7','ECT_HEADER_END','ECT_DEBUGFS_UNMOUNTED','ECT_EMS_INIT_READ_ONLY_COMPLETE','RC=0','ECT_HEADER_PARA_000E_REPORTED','STEP47H_ECT_EMS_INIT_AUDIT_COMPLETE; evidence only; no transfer, build, load or reboot']
    return len(rc)==66 and set(rc)=={'0'} and lines.count('[HOST] RAM_STAGE_GUARD_PASS')==2 and all('[HOST] '+x in lines for x in required) and not any(x.startswith(('[HOST] STOP:','[HOST] FAILED_PHASE=','[HOST] ACM_STOP:')) for x in lines)


def index_fix(raw):
    text=raw.decode();new=text
    for n in ('cap','dpower','freq'):
        pattern=r'(static int get_'+n+r'_index\([^\n]+\)\n\{\n[\s\S]*?\n\})'
        matches=re.findall(pattern,new);need(len(matches)==1,'Exact index function not found: '+n)
        old=matches[0];need(old.count('if (size == 0)')==1 and old.count('return min(i, size);')==1,'Index anchor changed: '+n)
        fixed=old.replace('if (size == 0)','if (!states || size <= 0)').replace('return min(i, size);','return min(i, size - 1);')
        new=new.replace(old,fixed,1)
    return ''.join(difflib.unified_diff(text.splitlines(True),new.splitlines(True),'a/'+ENERGY,'b/'+ENERGY)).encode()


def export_map(raw):
    result={}
    for line in raw.decode().splitlines():
        f=line.split();need(len(f)>=4 and re.fullmatch(r'0x[0-9a-fA-F]+',f[0]),'Malformed symvers')
        v=int(f[0],16);need(f[1] not in result or result[f[1]]==v,'Ambiguous symbol '+f[1]);result[f[1]]=v
    return result


def candidate_identity(s,b,diff):
    b.baseline(diff);src=s.WORK/'vendor-src';out=s.WORK/'build'
    need(b.git(src,'rev-parse','HEAD').decode().strip()==b.HEAD and b.git(src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==(s.WORK/'combined-candidate.diff').read_bytes(),'Candidate source changed')
    checked(src/b.DYNAMIC,s.DYNAMIC_SHA);checked(s.WORK/'candidate.patch',b.PATCH_SHA);checked(out/s.KO,s.KO_SHA)
    for n in ('.config','Module.symvers','include/config/kernel.release'):checked(out/n,b.BASE_HASHES[n])
    checked(src/ENERGY,ENERGY_SHA);checked(src/HDR,HDR_SHA)
    return src


def run_make(cmd,env,logfile,note):
    note('BUILD_TARGET '+repr(cmd[-1]))
    with logfile.open('ab') as f:
        p=subprocess.Popen(cmd,stdout=f,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        try:rc=p.wait(timeout=1800)
        finally:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=15)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
    with logfile.open('rb') as f:f.seek(max(0,logfile.stat().st_size-6000));note(f.read().decode(errors='replace'))
    need(rc==0,'Host build failed; preserve private build.log')


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    tag=time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex();path=P/('e850-r3-ect-probe-prepare-'+tag+'.log')
    with path.open('x',encoding='utf-8') as log:
        def note(s):print('[HOST] '+s,flush=True);log.write('[HOST] '+s+'\n');log.flush()
        try:
            note('LOG: '+str(path));need(prior_ok(checked(P/LOG,LOG_SHA).decode(errors='replace')),'STEP47-H evidence mismatch')
            b=load('e850-r3-ems-candidate-build.py','36afb51cea06cd55dc4b972d974de72b5fd58487aeaeaa5f98204328e9418509');s=load('e850-r3-ems-candidate-stage.py','41026093d03c9ed9f804ad14de5702b1f2732d3bfa07ec618861cd660dd33147')
            diff=checked(b.W/'combined.diff',b.DIFF_SHA);src=candidate_identity(s,b,diff)
            patch=index_fix(checked(src/ENERGY,ENERGY_SHA));b.git(src,'apply','--check','-',data=patch)
            p=P/('e850-r3-ems-energy-index-candidate-'+tag+'.patch')
            with p.open('xb') as f:f.write(patch)
            note('EMS_ENERGY_INDEX_PATCH_CHECK_PASS bytes='+str(len(patch))+' SHA256='+sha(patch)+' private='+p.name+'; unapplied, not a late-init fix')
            baseline_sym=checked(b.OLD/'Module.symvers',b.BASE_HASHES['Module.symvers']);exports=export_map(baseline_sym)
            need(all(k in exports for k in ('ect_get_block','copy_from_kernel_nofault','module_layout')),'Required bounded reader symbol not exported')
            cfg=b.config((b.OLD/'.config').read_bytes());need(cfg.get('CONFIG_ECT')=='m' and cfg.get('CONFIG_MODVERSIONS')=='y','Unexpected config')
            need(shutil.disk_usage(b.BASE).free>=12*1024**3,'Need >=12 GiB free for isolated prepared tree')
            env=dict(os.environ,PATH=str(b.LLVM)+':'+os.environ['PATH'])
            for k in ('KCONFIG_CONFIG','KBUILD_OUTPUT','KBUILD_SRC','KBUILD_EXTMOD','KBUILD_KCONFIG','KBUILD_EXTRA_SYMBOLS','KBUILD_MODPOST_WARN','KBUILD_MODPOST_NOFINAL','KBUILD_NOCMDDEP','MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','KBUILD_SIGN_PIN','KBUILD_BUILD_VERSION','KBUILD_BUILD_TIMESTAMP','KBUILD_BUILD_USER','KBUILD_BUILD_HOST'):env.pop(k,None)
            need('r450784e' in b.run(b.LLVM/'clang','--version',env=env).decode() and '14.0.7' in b.run(b.LLVM/'ld.lld','--version',env=env).decode(),'Toolchain identity mismatch')
            for k in ('make','modinfo','modprobe','git','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):need(shutil.which(k,path=env['PATH']) is not None,'Missing tool '+k)
            note('ECT_READER_BUILD_PREFLIGHT_PASS')
            need(input('Prepare isolated WSL build of a read-only ECT metadata reader ONLY. No board I/O. Type BUILD-ECT-READER: ')=='BUILD-ECT-READER','Not approved')
            work=Path(tempfile.mkdtemp(prefix='r3-ect-reader-',dir=b.BASE));tree=work/'vendor-src';out=work/'build';ext=work/'reader';out.mkdir();ext.mkdir();note('ECT_READER_DIR='+str(work))
            b.git(b.S,'worktree','add','--detach',tree,b.HEAD);b.git(tree,'apply','--index','-',data=diff)
            need(b.git(tree,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff and not b.git(tree,'diff','--name-only').strip() and not b.git(tree,'ls-files','--others','--exclude-standard').strip(),'Isolated baseline differs')
            checked(tree/HDR,HDR_SHA);shutil.copyfile(b.OLD/'.config',out/'.config');(ext/(MODULE+'.c')).write_text(C);(ext/'Makefile').write_text('obj-m := '+MODULE+'.o\n')
            cmd=['make','-C',str(tree),'O='+str(out),*b.FLAGS];lf=work/'build.log'
            run_make(cmd+['-j2','modules_prepare'],env,lf,note)
            checked(out/'.config',b.BASE_HASHES['.config']);checked(out/'include/config/kernel.release',b.BASE_HASHES['include/config/kernel.release'])
            (out/'Module.symvers').write_bytes(baseline_sym)
            run_make(cmd+['M='+str(ext),'-j2','modules'],env,lf,note)
            ko=ext/(MODULE+'.ko');need(ko.is_file() and not ko.is_symlink(),'Missing reader module');checked(out/'Module.symvers',b.BASE_HASHES['Module.symvers']);checked(out/'.config',b.BASE_HASHES['.config'])
            for k,v in [('name',MODULE),('vermagic',b.VERMAGIC),('depends','ect_parser'),('firmware',''),('softdep','')]:need(b.run('modinfo','-F',k,ko,env=env).decode().strip()==v,'Unexpected reader metadata '+k)
            imports=b.versions(b.run('modprobe','--dump-modversions',ko,env=env));need(all(k in imports for k in ('ect_get_block','copy_from_kernel_nofault','module_layout')) and all(exports.get(k)==v for k,v in imports.items()),'Reader import CRC mismatch')
            need('AArch64' in b.run(b.LLVM/'llvm-readelf','-h',ko,env=env).decode(),'Wrong ELF architecture')
            need(b.git(tree,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff,'Prepared source changed');candidate_identity(s,b,diff)
            note('ECT_READER_IMPORT_CRC_PASS count='+str(len(imports)));note('ECT_READER_FILE '+str(ko.relative_to(work))+' bytes='+str(ko.stat().st_size)+' SHA256='+b.digest(ko));note('ORIGINAL_R3_AND_EMS_CANDIDATE_UNCHANGED')
            note('STEP47I_ECT_READER_HOST_PASS; no board access, transfer or load; EMS patch unapplied')
        except (Exception,KeyboardInterrupt) as e:note('STOP: '+str(e)+'; preserve files and existing RAM, no retry');return 1
        finally:note('UPLOAD ONLY: '+str(path)+'; keep patch, binary and build.log private')
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

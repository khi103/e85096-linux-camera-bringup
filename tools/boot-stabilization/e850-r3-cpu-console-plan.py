#!/usr/bin/env python3
"""STEP40: targeted CPU/PSCI and console compatibility evidence, read-only."""
import hashlib, os, re, subprocess, sys, time
from pathlib import Path
P = Path('/mnt/c/Users/Public')
B = Path.home()/'soc-project/linux510-out-base'
W = B/'r3-regdb-6eyv3jp4'
S = W/'vendor-src'
O = W/'build'
REL = '5.10.157-debian-r3-g3b6b9ca51034-dirty'
PRIOR = 'e850-r3-audit-resume-20261208-225443-fed207.log'
PRIOR_SHA = 'c42dc505f9f0d9e972ec12dfb7d7e23e7aa332e67ed5d69d8c77f43c1880dea5'


def need(ok, msg):
    if not ok: raise RuntimeError(msg)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(p, sha):
    raw = p.read_bytes()
    need(digest(raw)==sha, 'Identity mismatch: '+str(p))
    return raw


def prior_ok(t):
    return all(re.search(r'(?m)^'+re.escape(x)+r'\s*$',t) for x in ('[HOST] LOCAL_RESIDUAL_AUDIT_COMPLETE','LIVE_MISSING_EVIDENCE_COMPLETE','[HOST] STEP39B_EVIDENCE_COMPLETE; no hardware reconfiguration or reboot')) and not re.search(r'(?m)^\[HOST\] STOP:',t)


def once(s, old, new):
    need(s.count(old)==1, 'Helper anchor mismatch: '+old[:70])
    return s.replace(old,new,1)


def static(note):
    def git(*args):
        return subprocess.run(['git','-C',str(S),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90).stdout
    need(git('rev-parse','HEAD').decode().strip()=='3b6b9ca5103485746684be1921bc01c0c04c8420','r3 source HEAD mismatch')
    diff=checked(W/'combined.diff','60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10')
    need(git('diff','--no-ext-diff','--no-textconv','--binary','HEAD')==diff,'r3 source diff mismatch')
    need(not git('ls-files','--others','--exclude-standard').strip(),'Unexpected untracked source')
    checked(O/'.config','ce14f5e364b6dfc5f4800ed1f29428fb3d725ac1fcef48c8fcfd759153147777')
    note('R3_BUILD_SOURCE_IDENTITY_PASS; tracked source/config only')
    src=O/'ext-e850-cpuhp/e850-cpuhp.c'
    raw=src.read_bytes();need(len(raw)<=24576,'Unexpected cpuhp source size')
    need(raw==(B/'ext-e850-cpuhp/e850-cpuhp.c').read_bytes(),'CPU hotplug source copy mismatch')
    note('CPUHP_SOURCE_SHA256 '+digest(raw)+'\n'+raw.decode(errors='replace'))
    mod=O/'ext-e850-cpuhp/e850-cpuhp.ko'
    h=digest(mod.read_bytes())
    need(h==digest((O/'module-root/lib/modules'/REL/'extra/e850-cpuhp.ko').read_bytes()),'CPU hotplug staged module mismatch')
    note('CPUHP_MODULE_SHA256 '+h)
    for rel,pattern in (
        ('arch/arm64/kernel/smp.c',r'of_get_cpu_mpidr|cpu_logical_map\(|__cpu_up\(|boot_secondary\('),
        ('arch/arm64/kernel/psci.c',r'cpu_boot|cpu_on|cpu_logical_map|cpu_kill'),
        ('drivers/firmware/psci/psci.c',r'psci_cpu_on|PSCI_FN_NATIVE\(.*CPU_ON|psci_to_linux_errno'),
        ('init/main.c',r'console_on_rootfs\(|unable to open an initial console'),
        ('drivers/tty/tty_io.c',r'console_device\(|MKDEV\(TTYAUX_MAJOR, 1\)'),
        ('drivers/tty/serial/samsung_tty.c',r'console=|ttySAC|s3c24xx_serial_probe|of_match_table'),
        ('drivers/soc/samsung/exynos-reboot.c',r'reset_reason_show|reset_reason_setup|androidboot\.bootreason|DEVICE_ATTR_RO\(reset_reason\)'),
    ):
        p=S/rel
        if not p.is_file(): note('SOURCE_ABSENT '+rel);continue
        raw=p.read_bytes();lines=raw.decode(errors='replace').splitlines();idx=set()
        for i,l in enumerate(lines):
            if re.search(pattern,l):idx.update(range(max(0,i-5),min(len(lines),i+9)))
        note('SOURCE '+rel+' SHA256 '+digest(raw)+'\n'+'\n'.join(f'{i+1}: {lines[i]}' for i in sorted(idx)[:180]))
    note('CPU_CONSOLE_SOURCE_EVIDENCE_COMPLETE')
    return h


def ps_code(helper, h):
    s=helper.PS
    s=once(s,'    # Operator approved one interrupt of the previous read-only query.\n    $p.Write([string][char]3)\n    Start-Sleep -Milliseconds 200\n','')
    start=s.index("    $null=Query 'HDMI_ENABLED'")
    end=s.index("    Write-Output 'LIVE_MISSING_EVIDENCE_COMPLETE'",start)
    queries=[
        ('LIVE_CPU_DT', 'for d in /sys/firmware/devicetree/base/cpus/cpu@*; do echo NODE=$d; for f in reg enable-method status; do echo PROP=$f; if test -r "$d/$f"; then od -An -tx1 "$d/$f"; else echo ABSENT; fi; done; done; echo PSCI; for f in /sys/firmware/devicetree/base/psci/compatible /sys/firmware/devicetree/base/psci/method; do if test -r "$f"; then od -An -tx1 "$f"; else echo ABSENT; fi; done'),
        ('CPUHP_IDENTITY', 'sha256sum /lib/modules/'+REL+'/extra/e850-cpuhp.ko; test -d /sys/module/e850_cpuhp && echo CPUHP_LOADED || echo CPUHP_NOT_LOADED'),
        ('UART_DT', 'for f in /sys/firmware/devicetree/base/aliases/serial* /sys/firmware/devicetree/base/chosen/stdout-path; do if test -r "$f"; then echo "$f"; tr "\\000" "\\n" < "$f"; fi; done; d=/sys/bus/platform/devices/13820000.serial; ls -ld "$d" "$d/driver" "$d/of_node" 2>/dev/null || true; ls -ld /sys/bus/platform/drivers/*uart* /sys/bus/platform/drivers/*serial* 2>/dev/null || true'),
        ('RESET_STRING', 'f=/sys/bus/platform/devices/11860000.reboot/reset_reason; if test -r "$f"; then echo BOOTREASON_ATTRIBUTE; cat "$f"; else echo BOOTREASON_ATTRIBUTE_ABSENT; fi'),
    ]
    commands=[]
    for label,cmd in queries:
        wrapped="timeout 10s sh -c '"+cmd+"'"
        commands.append("    $s=Query '"+label+"' '"+wrapped.replace("'","''")+"' $true")
        if label=='CPUHP_IDENTITY':
            commands.append("    if($s -notmatch '(?m)^"+h+r"\s+/lib/modules/"+re.escape(REL)+r"/extra/e850-cpuhp\.ko\s*$' -or $s -notmatch '(?m)^CPUHP_NOT_LOADED\s*$'){throw 'CPUHP module identity/state mismatch'}")
    return s[:start]+'\n'.join(commands)+'\n'+s[end:]


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    p=P/'e850-r3-audit-resume.py'
    raw=checked(p,'7f50b069922446b70490c436f732d28326b0983e6e2e4c5361aac1e11435376a')
    import types
    helper=types.ModuleType('verified_resume');exec(compile(raw,str(p),'exec'),helper.__dict__)
    a=helper.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20')
    path=P/('e850-r3-cpu-console-plan-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as a.LOG:
        try:
            a.note('LOG: '+str(path))
            need(prior_ok(checked(P/PRIOR,PRIOR_SHA).decode(errors='replace')),'STEP39B evidence missing')
            h=static(a.note)
            rc,t=a.powershell(ps_code(helper,h),160)
            need(rc==0 and re.search(r'(?m)^LIVE_MISSING_EVIDENCE_COMPLETE\s*$',t),'Target evidence incomplete')
            a.note('STEP40_CPU_CONSOLE_EVIDENCE_COMPLETE; no CPU online change or reboot')
        except (Exception,KeyboardInterrupt) as e:a.note('STOP: '+str(e)+'; no retry');return 1
        finally:a.note('UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

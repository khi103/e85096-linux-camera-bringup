#!/usr/bin/env python3
"""STEP47-A: host-only source evidence for staged thermal activation; no board I/O."""
import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

P = Path('/mnt/c/Users/Public')
W = Path.home() / 'soc-project/linux510-out-base/r3-regdb-6eyv3jp4'
S = W / 'vendor-src'
PRIOR = 'e850-r3-thermal-octal-resume-20261209-020602-0324c8.log'
PRIOR_SHA = 'c90e2004667dd5b98d1dd0cbb966866e2f8a1c5218883939a920fba0df515ec5'
HEAD = '3b6b9ca5103485746684be1921bc01c0c04c8420'
DIFF_SHA = '60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'
STAGE = '/e850-thermal-stage-resume-20261209-005716-0c960f'
HASHES = {
    'thermal-verified.tar.gz': 'c4635aefc9f77f6980a7d1c0789a4bea624387f58cee3f84a211ba1e91a02257',
    'freq-qos-tracer.ko': '3eecebf3d7aa7516666eda9b031823eda7d34e9825fce82baa4399e62d8dca6f',
    'ems.ko': '58895b5320b9e04a22d742f9df3b2216270ba5efc1ae5d30694c48c07c52fc6b',
    'exynos_thermal.ko': 'aac59c9167a0efb72ffdb5a4df57c9c7f58798014f73dda71558a6b3b2457b26',
}
SOURCE_HASHES = {
    'ecs.c': 'e7860e50ca17958ce5fe104ccf9556ec7c133288640b3ec2181a7e3757923811',
    'exynos_tmu_v2.c': '3771d2c0d7edb5a8a1e048051bf1f1ac67d7436c571aea133794e1afa3b96451',
    'exynos_acpm_tmu.c': 'd9901c953cfb54365cc440e78f71e85d94efdd83fdd5e490197af16d6c877ce0',
}
ROOTS = ('kernel/sched/ems', 'drivers/cpufreq', 'drivers/thermal/samsung',
         'drivers/soc/samsung/ect_parser', 'include/linux/ems.h')


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def prior_ok(text):
    lines = text.splitlines()
    markers = ('EXISTING_RAM_PAYLOAD_HASH_PASS', 'DECODER_BINARY_PROBE_PASS',
               'DECODE_BLOCKS 310/310', 'ARCHIVE_TRANSFER_HASH_PASS',
               'THERMAL_STAGE_HASHES_PASS', 'RAM_THERMAL_STAGE_COMPLETE', 'RC=0',
               'STEP46_OCTAL_RESUME_RAM_STAGE_PASS '+STAGE+'; no retransmission, module load or reboot')
    return (all('[HOST] '+x in lines for x in markers)
            and all('[HOST] '+h+'  '+STAGE+'/'+n in lines for n,h in HASHES.items())
            and 'ONLINE=0-7' in lines and 'RAM_STORAGE_OFF_CPUHP_UNLOADED' in lines
            and lines.count('[HOST] RAM_STAGE_GUARD_PASS') == 2
            and not any(x.startswith(('[HOST] STOP:', '[HOST] FAILED_PHASE=', '[HOST] ACM_STOP:')) for x in lines))


def git(*args):
    result = subprocess.run(['git', '-C', str(S), *args], capture_output=True,
                            timeout=90, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    need(result.returncode == 0, 'git '+args[0]+' failed: '+result.stderr.decode(errors='replace')[:500])
    return result.stdout


def collect(note):
    need(git('rev-parse', 'HEAD').decode().strip() == HEAD, 'Source HEAD mismatch')
    diff = (W/'combined.diff').read_bytes()
    need(sha(diff) == DIFF_SHA and git('diff', '--no-ext-diff', '--no-textconv', '--binary', 'HEAD') == diff,
         'Tracked source diff mismatch')
    need(not git('ls-files', '--others', '--exclude-standard').strip(), 'Unexpected untracked source')
    note('SOURCE_IDENTITY_PASS HEAD='+HEAD+' DIFF_SHA256='+DIFF_SHA)
    paths = sorted(set(git('ls-files', '--', *ROOTS).decode().splitlines()))
    sources = {}
    for name in paths:
        if Path(name).suffix in ('.c', '.h') or Path(name).name in ('Makefile', 'Kconfig'):
            p = S/name
            need(p.is_file() and not p.is_symlink(), 'Source file missing or symlink: '+name)
            raw = p.read_bytes()
            sources[name] = (raw, raw.decode(errors='replace').splitlines())
    for basename, digest in SOURCE_HASHES.items():
        matches = [n for n in sources if Path(n).name == basename]
        need(len(matches) == 1 and sha(sources[matches[0]][0]) == digest, 'Known source mismatch: '+basename)
    note('KNOWN_THERMAL_ECS_SOURCE_HASHES_PASS')
    # Full files where practical; targeted source for the still-open initialization and IPC questions.
    init = re.compile(r'\b(?:ems_probe|ems_init|ecs_governor_register|module_init|module_platform_driver|register_trace_android_[a-zA-Z0-9_]+)\s*\(')
    risks = re.compile(r'\b(?:cpu_up|cpu_down|add_cpu|remove_cpu|device_online|device_offline|cpuhp_setup_state\w*|psci_cpu_off|panic|BUG_ON|cal_dfs_set_rate|acpm_ipc_send_data\w*)\s*\(')
    ect = re.compile(r'ect_ap_thermal_get_function|hotplug_(?:enable|in_threshold|out_threshold)|hotplug_(?:in|out)|AP_THERMAL|ect_parse|sysfs_create|debugfs_create|DEVICE_ATTR', re.I)
    tmu = re.compile(r'exynos_tmu_probe|exynos_get_temp|exynos_throttle_cpu_hotplug|exynos_acpm_tmu_|ecs_request|thermal_zone_device_(?:enable|register)|ect_ap_thermal_get_function|hotplug_(?:enable|in|out)|acpm_ipc_send_data|request_threaded_irq', re.I)
    groups = {'FREQ_QOS': {}, 'EMS_INIT_GOVERNORS': {}, 'EMS_RISK_CALLS': {}, 'TMU_ACPM_ECT': {}}
    for name, (_, lines) in sources.items():
        b = Path(name).name
        in_ems = name.startswith('kernel/sched/ems/')
        in_ect = name.startswith('drivers/soc/samsung/ect_parser/')
        qos = bool(re.search(r'freq[-_]qos[-_]tracer', b))
        if name.startswith('drivers/cpufreq/') and (qos or (b in ('Makefile','Kconfig') and any('QOS_TRACER' in x or 'qos-tracer' in x for x in lines))):
            groups['FREQ_QOS'][name] = set(range(len(lines))) if qos else {i for i,x in enumerate(lines) if re.search(r'QOS_TRACER|qos-tracer',x)}
        if in_ems and b != 'ecs.c':
            hits = {i for i,x in enumerate(lines) if init.search(x)}
            if hits:
                groups['EMS_INIT_GOVERNORS'][name] = set(range(len(lines))) if len(lines) <= 900 else hits
        if in_ems or name == 'include/linux/ems.h':
            hits = {i for i,x in enumerate(lines) if risks.search(x)}
            if hits:
                groups['EMS_RISK_CALLS'][name] = hits
        if b in ('exynos_tmu_v2.c', 'exynos_acpm_tmu.c') or in_ect:
            hits = {i for i,x in enumerate(lines) if (ect if in_ect else tmu).search(x)}
            if hits:
                groups['TMU_ACPM_ECT'][name] = set(range(len(lines))) if b == 'exynos_acpm_tmu.c' and len(lines) <= 700 else hits
    need(any(Path(n).suffix == '.c' for n in groups['FREQ_QOS']), 'Frequency QoS tracer implementation not located')
    need(groups['EMS_INIT_GOVERNORS'] and any(Path(n).name == 'exynos_tmu_v2.c' for n in groups['TMU_ACPM_ECT']), 'Required EMS/TMU source anchors missing')
    # Bound the private log and record any omitted ranges; capture is not a safety PASS.
    remaining = 6500
    for group, entries in groups.items():
        note('GROUP '+group+' files='+str(len(entries))+'\n'+'\n'.join(entries))
        for name, hits in entries.items():
            raw, lines = sources[name]
            idx = sorted({j for i in hits for j in range(max(0,i-16),min(len(lines),i+29))})
            limit = min(1200, remaining)
            take = idx[:limit]
            note('SOURCE '+name+' SHA256='+sha(raw)+' selected='+str(len(idx))+' printed='+str(len(take))+' total='+str(len(lines)))
            for i in take:
                note(str(i+1)+': '+lines[i])
            remaining -= len(take)
            if len(take) != len(idx):
                note('SOURCE_CONTEXT_LIMIT '+name+' omitted='+str(len(idx)-len(take)))
    note('STEP47A_ACTIVATION_SOURCE_EVIDENCE_COMPLETE; manual review required; no board access')


def main():
    need(os.geteuid() != 0 and not sys.argv[1:], 'Ordinary WSL user; no sudo or arguments')
    logpath = P/('e850-r3-thermal-activation-review-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with logpath.open('x', encoding='utf-8', newline='\n') as log:
        def note(s):
            print('[HOST] '+s, flush=True)
            log.write('[HOST] '+s+'\n'); log.flush()
        try:
            note('LOG: '+str(logpath))
            raw = (P/PRIOR).read_bytes()
            need(sha(raw) == PRIOR_SHA and prior_ok(raw.decode(errors='replace')), 'STEP46 PASS evidence mismatch')
            note('STEP46_PRIOR_RAM_STAGE_PASS; no repeated transfer, no board command')
            collect(note)
        except (Exception, KeyboardInterrupt) as e:
            note('STOP: '+str(e)+'; no retry or forced power cut')
            return 1
        finally:
            note('UPLOAD ONLY: '+str(logpath)+'; private source excerpts, do not publish')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as e:
        print('STOP: '+str(e), file=sys.stderr)
        sys.exit(1)

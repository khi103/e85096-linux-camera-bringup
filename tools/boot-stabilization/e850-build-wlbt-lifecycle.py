#!/usr/bin/env python3
"""Guarded incremental native-HCI lifetime candidate. Host only, never install."""
import difflib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile
import time
import types
import zipfile

P = Path('/mnt/c/Users/Public')
BT = 'drivers/misc/samsung/scsc_bt/'
PREVIOUS = 'e850-wlbt-bluez-transport-20261212-165142-0ke82ecd.zip'
PREVIOUS_SHA = '1b43a7f179ae9a67100138fbf9293630e1c30e6a0636f203926bf29dedd27c06'
CORE = 'e850-wlbt-lifecycle-20261212-171818-ozf4dv_h.zip'
CORE_SHA = '3aaacbbe9832bca54318e9409f5ff1ed6f6848c9fbc15f129f9509300a40601a'
OLD_HELPER = 'e850-resume-wlbt-bluez-transport.py'
OLD_HELPER_SHA = '49a60810f39f1a02bd4d105045997954388adfe4e928178ef316ac76df010bec'
PACKAGE_SHA = '2dee3719a921ff1afa7f0742d5b2e6145ac33a7771b622c27987f0c851f2463a'
KO_SHA = '2c4673413ab047d4d74e709584a29dceeb05673efd1ef4d2cdd518e67730ccba'
NAMES = ('scsc_bluez.c', 'scsc_bt_module.c', 'scsc_bt_priv.h', 'scsc_shm.c', 'scsc_shm.h')


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def exact(path, digest, limit=64 * 1024 * 1024):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= limit,
         'Missing/unsafe input ' + str(path))
    data = path.read_bytes()
    need(sha(data) == digest, 'Identity differs ' + str(path))
    return data


def evidence(raw, count):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        need(len(names) == len(set(names)) and len(names) <= count + 2 and
             sum(i.file_size for i in z.infolist()) <= 32 * 1024 * 1024 and
             z.testzip() is None, 'Archive inventory/CRC differs')
        mf = json.loads(z.read('manifest.json'))
        files = mf['files']
        need(len(files) == count and set(names) - set(files) <= {'manifest.json', 'session.log'},
             'Manifest inventory differs')
        data = {n: z.read(n) for n in files}
        need(all([len(v), sha(v)] == files[n] for n, v in data.items()), 'Manifest hash differs')
        return mf, data, z.read('session.log').decode()


def sources(previous, core):
    pm, old, log = evidence(previous, 26)
    cm, actual, clog = evidence(core, 175)
    need(pm['rc'] == 0 and pm['runtime'] == 'NOT_RUN' and 'BT_BLUEZ_HOST_BUILD_ABI_PASS ' in log
         and 'BUILD_RC=0' in log and KO_SHA in log and PACKAGE_SHA in log,
         'Prior native module success not established')
    need(cm['git_head'] == '3b6b9ca5103485746684be1921bc01c0c04c8420' and
         cm['package_sha256'] == PACKAGE_SHA and cm['runtime'] == 'NOT_RUN' and
         'WLBT_LIFECYCLE_SOURCE_CAPTURED files=175 bytes=2419250' in clog,
         'Core source collection differs')
    reviewed = {BT + n: old['reviewed-source/' + BT + n] for n in NAMES}
    return reviewed, actual


def replace(s, old, new):
    need(s.count(old) == 1, 'Unexpected source anchor: ' + repr(old[:100]))
    return s.replace(old, new, 1)


def section(s, start, stop, func):
    a = s.index(start)
    b = s.index(stop, a + len(start))
    return s[:a] + func(s[a:b]) + s[b:]


def transform(old):
    bluez = old[BT + 'scsc_bluez.c'].decode()
    bluez = replace(bluez, 'static DEFINE_MUTEX(bluez_state_lock);', '''static DEFINE_MUTEX(bluez_state_lock);
/* Never acquire this mutex while holding the MX or BT start mutex.
 * Only process-context native H4 data and unlocked close/remove drain use it. */
static DEFINE_MUTEX(bluez_io_lock);
static bool io_online;
static bool transport_failed;''')
    bluez = replace(bluez, 'static void slsi_bt_fs_read_func(struct work_struct *work)', '''void slsi_bt_notify_failure(void);
void slsi_bt_quiesce_io(void);

void slsi_bt_quiesce_io(void)
{
    WRITE_ONCE(terminate_read, true);
    mutex_lock(&bluez_io_lock);
    io_online = false;
    mutex_unlock(&bluez_io_lock);
}

static ssize_t bluez_read_transport(void)
{
    ssize_t ret = -ESHUTDOWN;
    mutex_lock(&bluez_io_lock);
    if (io_online && !READ_ONCE(terminate_read))
        ret = scsc_bt_shm_h4_kernel_read(&s_file, (char *)receive_buffer,
                                         sizeof(receive_buffer));
    mutex_unlock(&bluez_io_lock);
    return ret;
}

static ssize_t bluez_write_transport(const char *buf, size_t len)
{
    ssize_t ret = -ESHUTDOWN;
    mutex_lock(&bluez_io_lock);
    if (io_online && !READ_ONCE(terminate_read))
        ret = scsc_bt_shm_h4_kernel_write(buf, len);
    mutex_unlock(&bluez_io_lock);
    return ret;
}

static void slsi_bt_fs_read_func(struct work_struct *work)''')
    bluez = replace(bluez, '''        ret = scsc_bt_shm_h4_kernel_read(&s_file, (char *)receive_buffer,
                                         sizeof(receive_buffer));
        if (READ_ONCE(terminate_read))''', '''        ret = bluez_read_transport();
        if (READ_ONCE(terminate_read))''')
    bluez = replace(bluez, '''        if (ret <= 0)
            break;''', '''        if (ret <= 0) {
            slsi_bt_notify_failure();
            break;
        }''')
    bluez = replace(bluez, '''            dev->stat.err_rx++;
            break;''', '''            dev->stat.err_rx++;
            slsi_bt_notify_failure();
            break;''')
    def open_change(s):
        s = replace(s, '''    const struct file_operations *fs = READ_ONCE(bt_fs);
    int err;

    if (!READ_ONCE(bluez_live) || !fs || !READ_ONCE(dev_ref))
        return -ENODEV;''', '''    const struct file_operations *fs;
    unsigned long generation;
    int err;

    mutex_lock(&bluez_state_lock);
    fs = bt_fs;
    generation = state_generation;
    if (!bluez_live || !requested || transport_failed || !fs || !dev_ref ||
        READ_ONCE(hdev) != dev || registered_generation != generation) {
        mutex_unlock(&bluez_state_lock);
        return -ENODEV;
    }
    mutex_unlock(&bluez_state_lock);''')
        return replace(s, '''    WRITE_ONCE(terminate_read, false);
    INIT_WORK(&read_work, slsi_bt_fs_read_func);''', '''    /* Revalidate AFTER the vendor open, which can sleep across recovery.
     * Lock order is io -> state, never state -> io or state -> vendor. */
    mutex_lock(&bluez_io_lock);
    mutex_lock(&bluez_state_lock);
    if (!bluez_live || !requested || transport_failed || !dev_ref ||
        generation != state_generation || READ_ONCE(hdev) != dev) {
        err = -ENODEV;
    } else {
        io_online = true;
        WRITE_ONCE(terminate_read, false);
    }
    mutex_unlock(&bluez_state_lock);
    mutex_unlock(&bluez_io_lock);
    if (err) {
        fs->release(NULL, NULL);
        destroy_workqueue(wq);
        wq = NULL;
        return err;
    }
    INIT_WORK(&read_work, slsi_bt_fs_read_func);''')
    bluez = section(bluez, 'static int slsi_bt_open(', 'static int slsi_bt_close(', open_change)
    bluez = replace(bluez, '''    WRITE_ONCE(terminate_read, true);
    cancel_work_sync(&read_work);''', '''    slsi_bt_quiesce_io();
    cancel_work_sync(&read_work);''')
    bluez = replace(bluez, 'if (!len || len > 0xffff || !READ_ONCE(wq))', 'if (!len || len > 0xffff)')
    bluez = replace(bluez, 'ret = scsc_bt_shm_h4_kernel_write((const char *)frame, len + 1);',
                    'ret = bluez_write_transport((const char *)frame, len + 1);')
    bluez = replace(bluez, 'parent = (bluez_live && requested && dev_ref) ?',
                    'parent = (bluez_live && requested && !transport_failed && dev_ref) ?')
    bluez = replace(bluez, '''                WRITE_ONCE(hdev, new);
                ret = hci_register_dev(new);''', '''                /* hci_register_dev can queue power_on before returning. */
                WRITE_ONCE(registered_generation, generation);
                WRITE_ONCE(hdev, new);
                ret = hci_register_dev(new);''')
    bluez = replace(bluez, '                    registered_generation = generation;\n', '')
    bluez = replace(bluez, '''        requested = false; /* No implicit recovery activation. */''', '''        requested = false; /* No implicit recovery activation. */
        transport_failed = false;
        WRITE_ONCE(terminate_read, true);''')
    bluez = replace(bluez, 'void slsi_bt_notify_remove(void)\n{', '''/* Called from stop_on_failure with MX locks held: publish only. Never
 * drain I/O, unregister HCI, or wait for the vendor release here. */
void slsi_bt_notify_failure(void)
{
    mutex_lock(&bluez_state_lock);
    if (!transport_failed || requested) {
        transport_failed = true;
        requested = false;
        state_generation++;
    }
    WRITE_ONCE(terminate_read, true);
    if (bluez_live)
        schedule_work(&lifecycle_work);
    mutex_unlock(&bluez_state_lock);
}

void slsi_bt_notify_remove(void)
{''')
    bluez = replace(bluez, '''    if (!bluez_live || (on && !dev_ref))''',
                    '''    if (!bluez_live || (on && (!dev_ref || transport_failed)))''')
    bluez = replace(bluez, '''        requested = on;
        state_generation++;''', '''        requested = on;
        if (!on)
            WRITE_ONCE(terminate_read, true);
        state_generation++;''')
    bluez = replace(bluez, '''    rfkill_unregister(btz_rfkill);
    cancel_work_sync(&lifecycle_work);''', '''    rfkill_unregister(btz_rfkill);
    slsi_bt_quiesce_io();
    cancel_work_sync(&lifecycle_work);''')
    mod = old[BT + 'scsc_bt_module.c'].decode()
    mod = replace(mod, 'static DEFINE_MUTEX(bt_start_mutex);', '''static DEFINE_MUTEX(bt_start_mutex);
static atomic_t h4_open_claim = ATOMIC_INIT(0);
static bool bt_removing;''')
    mod = section(mod, 'static bool bt_stop_on_failure(', 'static void bt_failure_reset(',
                  lambda s: replace(s, 'atomic_inc(&bt_service.error_count);',
                                    'atomic_inc(&bt_service.error_count);\n\tslsi_bt_notify_failure();'))
    mod = section(mod, 'int slsi_sm_bt_service_start(void)', '#ifdef CONFIG_SCSC_ANT\n/* Start the ANT service */',
                  lambda s: replace(s, 'if (common_service.maxwell_core == NULL) {',
                                    'if (bt_removing || common_service.maxwell_core == NULL) {'))
    mod = section(mod, 'static int scsc_bt_h4_open(', 'static int scsc_bt_h4_release(',
                  lambda s: replace(s, '''\tif (!bt_service.h4_users) {
\t\tret = slsi_sm_bt_service_start();
\t\tif (0 == ret)
\t\t\tbt_service.h4_users = true;
\t} else {
\t\tret = -EBUSY;
\t}''', '''\t/* Native HCI and character-device opens share one exclusive claim. */
\tif (atomic_cmpxchg(&h4_open_claim, 0, 1) != 0)
\t\treturn -EBUSY;
\tret = slsi_sm_bt_service_start();
\tif (ret == 0)
\t\tbt_service.h4_users = true;
\telse
\t\tatomic_set(&h4_open_claim, 0);'''))
    mod = section(mod, 'static int scsc_bt_h4_release(', '#ifdef CONFIG_SCSC_ANT\nstatic int scsc_ant_release(',
                  lambda s: replace(s, '\n\treturn 0;\n}', '\n\tatomic_set(&h4_open_claim, 0);\n\treturn 0;\n}'))
    def probe_change(s):
        s = replace(s, 'common_service.maxwell_core = mx;', 'common_service.maxwell_core = mx;\n\tbt_removing = false;')
        return replace(s, '''\tslsi_bt_notify_probe(bt_service.dev,
\t\t\t     &scsc_bt_shm_fops,
\t\t\t     &bt_service.error_count,
\t\t\t     &bt_service.read_wait);''', '''\t/* A failed cleanup cannot re-arm the native path merely on probe. */
\tif (!bt_service.service_started && !bt_service.service &&
\t    !bt_service.bsmhcp_protocol && !atomic_read(&bt_service.service_users))
\t\tslsi_bt_notify_probe(bt_service.dev, &scsc_bt_shm_fops,
\t\t\t\t     &bt_service.error_count, &bt_service.read_wait);
\telse
\t\tSCSC_TAG_ERR(BT_COMMON, "Native HCI held: previous service not clean\\n");''')
    mod = section(mod, 'void slsi_bt_service_probe(', '/* The MX instance is now unavailable */', probe_change)
    def remove_change(s):
        s = replace(s, '''\tif (reason == SCSC_MODULE_CLIENT_REASON_RECOVERY &&
\t    bt_service.recovery_level != 0) {''', '''\tbt_removing = true;
\t/* Notify BEFORE the vendor waits for H4 release. Do not wait for HCI
\t * unregister: its close may itself wait for the next probe. */
\tslsi_bt_notify_remove();
#if defined(CONFIG_SCSC_BT_BLUEZ) || defined(CONFIG_SCSC_BT_BLUEZ_MODULE)
\tmutex_unlock(&bt_start_mutex);
\tslsi_bt_quiesce_io();
\tmutex_lock(&bt_start_mutex);
#endif

\tif (reason == SCSC_MODULE_CLIENT_REASON_RECOVERY &&
\t    bt_service.recovery_level != 0) {''')
        return replace(s, '\n\tslsi_bt_notify_remove();\n\tput_device(bt_service.dev);', '\n\tput_device(bt_service.dev);')
    mod = section(mod, 'static void slsi_bt_service_remove(', '/* BT service driver registration interface */', remove_change)
    priv = old[BT + 'scsc_bt_priv.h'].decode()
    priv = replace(priv, 'void slsi_bt_notify_remove(void);',
                   'void slsi_bt_notify_remove(void);\nvoid slsi_bt_notify_failure(void);\nvoid slsi_bt_quiesce_io(void);')
    priv = replace(priv, '#define slsi_bt_notify_remove()',
                   '#define slsi_bt_notify_remove()\n#define slsi_bt_notify_failure()\n#define slsi_bt_quiesce_io()')
    shm = old[BT + 'scsc_shm.c'].decode()
    shm = section(shm, 'static ssize_t scsc_bt_shm_h4_queue_sync_helper_buffer(', 'static ssize_t scsc_bt_shm_h4_read_buffer(',
                  lambda s: replace(s, '\t\tif (!found) {\n\t\t\tret = wait_event_interruptible_timeout',
                                    '\t\tif (!found) {\n\t\t\tif (kernel_buffer)\n\t\t\t\treturn -EAGAIN;\n\t\t\tret = wait_event_interruptible_timeout'))
    shm = replace(shm, '''\t\tret = scsc_bt_shm_h4_queue_sync_helper_buffer(buf, len, kernel_buffer);
\t\tif (ret > 0) {''', '''\t\tret = scsc_bt_shm_h4_queue_sync_helper_buffer(buf, len, kernel_buffer);
\t\tif (kernel_buffer && ret < 0)
\t\t\tbreak;
\t\tif (ret > 0) {''')
    shm = replace(shm, '''\t\tconsumed += res;
\t}

\tif (0 == ret && 0 == consumed) {''', '''\t\tconsumed += res;
\t\tif (kernel_buffer && !consumed && !atomic_read(&bt_service.error_count)) {
\t\t\tret = -EAGAIN;
\t\t\tbreak;
\t\t}
\t}

\tif (0 == ret && 0 == consumed) {''')
    updated = dict(old)
    for n, s in (('scsc_bluez.c', bluez), ('scsc_bt_module.c', mod),
                 ('scsc_bt_priv.h', priv), ('scsc_shm.c', shm)):
        updated[BT+n] = s.encode()
    return updated


def load_helper():
    raw = exact(P/OLD_HELPER, OLD_HELPER_SHA, 1024*1024)
    module = types.ModuleType('prior_transport')
    module.__file__ = str(P/OLD_HELPER)
    exec(compile(raw, module.__file__, 'exec'), module.__dict__)
    return module


def host(note, collected):
    t = load_helper()
    old, core = sources(exact(P/PREVIOUS, PREVIOUS_SHA), exact(P/CORE, CORE_SHA))
    new = transform(old)
    need({n: sha(v) for n,v in new.items()} == OUTPUT_SHA, 'Reviewed output identity differs')
    b = t.helper(P/t.HELPER)
    delta = b.check_baseline()
    cfg, sym, graph = t.evidence(t.checked(P/t.EVID,t.EVID_SHA,4*1024*1024))
    rows, exports, filtered = t.split_exports(sym)
    need(t.read(b.OLD/'.config') == cfg and t.read(b.OLD/'Module.symvers') == sym,
         'Original config/ABI changed')
    work = t.OUT/t.WORK
    tree, out = work/'vendor-src', work/'build'
    mod = tree/t.BT
    t.source_clean(b,tree,delta,old)
    # All actual MX/HCI sources used for the lifetime review, not only anchors.
    for n, raw in core.items():
        rel = n.removeprefix('source/')
        p = tree/rel
        need(p.resolve() == tree.resolve()/rel and t.read(p,4*1024*1024) == raw,
             'Reviewed core differs ' + rel)
    current = t.read(out/'.config')
    t.config_delta(cfg,current)
    need(t.config(current).get('CONFIG_SCSC_ANT','n') == 'n', 'ANT topology not reviewed')
    t.checked(out/'include/config/kernel.release',b.HASHES['include/config/kernel.release'])
    need(t.read(out/'Module.symvers') == filtered, 'Retained filtered symbols changed')
    ko = mod/'scsc_bt.ko'
    oldraw = exact(ko,KO_SHA)
    prior_package = exact(work/'wlbt-bluez-host-only.tar.gz',PACKAGE_SHA)
    with tarfile.open(fileobj=io.BytesIO(prior_package),mode='r:gz') as tar:
        need(tar.extractfile('scsc_bt.ko').read() == oldraw and
             tar.extractfile('candidate.config').read() == current, 'Prior package contents differ')
        fw = tar.extractfile('wlbt-firmware-host-only.tar.gz').read()
    t.firmware(fw)
    need(exact(t.FW,t.FW_SHA) == fw, 'Retained firmware differs')
    env = dict(os.environ,PATH=str(b.LLVM)+':'+os.environ['PATH'])
    for k in tuple(env):
        if k.startswith(('KBUILD_','KCONFIG_')) or k in ('MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','ARCH','CROSS_COMPILE','LLVM','LLVM_IAS'):
            env.pop(k,None)
    for k in ('make','git','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):
        need(shutil.which(k,path=env['PATH']) is not None,'Missing tool '+k)
    need('r450784e' in b.run(b.LLVM/'clang','--version',env=env).decode() and
         '14.0.7' in b.run(b.LLVM/'ld.lld','--version',env=env).decode(),'Toolchain differs')
    need(shutil.disk_usage(work).free>=2*1024**3,'Need 2 GiB free')
    def info(p,k):return b.run('modinfo','-F',k,p,env=env).decode().strip()
    def imp(p):return t.imports(b.run('modprobe','--dump-modversions',p,env=env),rows,True)
    oi,od = imp(ko)
    need(len(oi)==126 and od==t.depnames(info(ko,'depends')), 'Retained module imports differ')
    t.check_exports(t.read(mod/'Module.symvers'),exports)
    metadata = {k:info(ko,k) for k in ('name','vermagic','firmware','softdep','signer','sig_id','sig_key','sig_hashalgo')}
    need(metadata['name']=='scsc_bt' and metadata['vermagic']==t.VERMAGIC,'Retained module metadata differs')
    backup = work/'before-bluez-lifecycle'
    dest = work/'wlbt-bluez-lifecycle-host-only.tar.gz'
    need(not os.path.lexists(backup) and not os.path.lexists(dest),'Lifecycle attempt already exists; no automatic retry')
    backup.mkdir(mode=0o700)
    (backup/'scsc_bt.ko').write_bytes(oldraw)
    (backup/'Module.symvers').write_bytes(t.read(mod/'Module.symvers'))
    (backup/'candidate.config').write_bytes(current)
    log = backup/'lifecycle-build.log'
    changed = {n:v for n,v in new.items() if v!=old[n]}
    patch = []
    for n,v in changed.items():
        (backup/Path(n).name).write_bytes(old[n])
        patch.extend(difflib.unified_diff(old[n].decode().splitlines(keepends=True),v.decode().splitlines(keepends=True),'a/'+n,'b/'+n))
    collected['reviewed-lifecycle.patch'] = ''.join(patch).encode()
    (backup/'reviewed-lifecycle.patch').write_bytes(collected['reviewed-lifecycle.patch'])
    for n,v in changed.items():
        p = tree/n
        need(p.resolve()==tree.resolve()/n and t.read(p)==old[n],'Source changed before edit '+n)
        fd,tmp = tempfile.mkstemp(prefix='.e850-lifetime-',dir=p.parent)
        try:
            with os.fdopen(fd,'wb') as f:f.write(v);f.flush();os.fsync(f.fileno())
            os.chmod(tmp,p.stat().st_mode&0o777);os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        collected['reviewed-source/'+n]=v
        note('REVIEWED_SOURCE '+n+' '+sha(v))
    t.source_clean(b,tree,delta,new)
    note('RETAINED_SOURCE_CONFIG_ABI_PASS; one scoped incremental build')
    try:
        b.build(['make','-C',str(tree),'O='+str(out),*b.FLAGS,'M='+str(mod),'-j2','modules'],env,log,note)
    finally:
        if log.is_file():collected['build.log']=t.read(log,8*1024*1024)
    t.source_clean(b,tree,delta,new)
    need(t.read(out/'.config')==current and t.read(out/'Module.symvers')==filtered,'Config/ABI input changed')
    t.checked(out/'include/config/kernel.release',b.HASHES['include/config/kernel.release'])
    t.check_exports(t.read(mod/'Module.symvers'),exports)
    need('scsc_bluez.o' in {Path(x).name for x in t.read(mod/'scsc_bt.mod').decode().split()},'Native object absent')
    ni,nd = imp(ko)
    need(nd==od==t.depnames(info(ko,'depends')) and all(info(ko,k)==v for k,v in metadata.items()),'Module dependencies/metadata changed')
    hdr=b.run(b.LLVM/'llvm-readelf','-h',ko,env=env).decode()
    need('AArch64' in hdr and 'REL (Relocatable file)' in hdr,'Wrong ELF architecture')
    raw=t.read(ko);need(sha(raw)!=KO_SHA,'No new module')
    order=t.closure(graph,['scsc_wlan','scsc_bt'],{'scsc_bt':sorted(nd)})
    root=b.OLD/'module-root/lib/modules'/t.REL
    for n in order:
        if n=='scsc_bt':continue
        v=graph['modules'][n];need(len(t.checked(root/v['path'],v['sha256']))==v['bytes'],'Dependency size differs '+n)
    need(b.check_baseline()==delta and exact(work/'wlbt-bluez-host-only.tar.gz',PACKAGE_SHA)==prior_package,
         'Prior baseline or package changed')
    meta={'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','prior_package_sha256':PACKAGE_SHA,
          'new_module':{'bytes':len(raw),'sha256':sha(raw),'imports':len(ni),'exports':len(exports),'depends':sorted(nd)},
          'release':t.REL,'dependency_order':order,'source_changes':{n:sha(v) for n,v in new.items()},
          'limits':'Native lifetime candidate only. Full recovery, IRQ/MIF removal, raw userspace, module exit and RF are NOT VALIDATED. No auto-rearm after fault.'}
    t.package(dest,{'scsc_bt.ko':raw,'candidate.config':current,'wlbt-firmware-host-only.tar.gz':fw},meta)
    note('BT_BLUEZ_LIFECYCLE_HOST_ABI_PASS '+json.dumps(meta['new_module'],sort_keys=True))
    note('CANDIDATE_NOT_FOR_INSTALL '+str(dest)+' SHA256='+b.digest(dest))


def main():
    need(len(sys.argv)==1 and os.geteuid()!=0,'Ordinary WSL only, no arguments')
    folder=Path(tempfile.mkdtemp(prefix='e850-wlbt-lifecycle-build-'+time.strftime('%Y%m%d-%H%M%S')+'-',dir=P))
    files={}
    with (folder/'session.log').open('x',encoding='utf-8',buffering=1) as log:
        def note(s):print(s,flush=True);print(s,file=log,flush=True)
        try:
            host(note,files);rc=0
            note('HOST_ONLY_COMPLETE; no board I/O, install or radio activation')
        except Exception as e:
            note('STOP '+type(e).__name__+': '+str(e));rc=1
        note('RESULT '+str(folder)+'.zip')
    files['session.log']=(folder/'session.log').read_bytes()
    files['manifest.json']=(json.dumps({'kind':'PRIVATE_HOST_EVIDENCE','rc':rc,'runtime':'NOT_RUN',
        'files':{n:[len(v),sha(v)] for n,v in files.items()}},sort_keys=True,indent=2)+'\n').encode()
    with zipfile.ZipFile(str(folder)+'.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,v in files.items():z.writestr(n,v)
    with zipfile.ZipFile(str(folder)+'.zip') as z:
        need(z.testzip() is None and all(z.read(n)==v for n,v in files.items()),'ZIP readback differs')
    return rc


OUTPUT_SHA = {'drivers/misc/samsung/scsc_bt/scsc_bluez.c': '079ab7620380d4f38b6175c8bdeddf8d2b1d9217f37a23f2c95d993a04ee5c19', 'drivers/misc/samsung/scsc_bt/scsc_bt_module.c': '6b42ccbe3d96fa400c4fbd446d080b0d8ebdf731ee8f0321de2b29b06e10f162', 'drivers/misc/samsung/scsc_bt/scsc_bt_priv.h': '1dd270c55467b5471b0c697aef84c212f07ca0dc44797cef067bda9382986149', 'drivers/misc/samsung/scsc_bt/scsc_shm.c': '4950ab1e9fd3e2f31c9131cebca44adcca2ae18a242f2f5169b2691ab9e56ce9', 'drivers/misc/samsung/scsc_bt/scsc_shm.h': 'c7c6fc90d669ba0c0fff7448bbaecd557eefcb6275c8529b3f646645cf85274d'}
if __name__=='__main__':
    sys.exit(main())

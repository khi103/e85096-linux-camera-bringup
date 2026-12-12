#!/usr/bin/env python3
"""Resume reviewed actual BlueZ PM/HCI source closure, host-only.
Preserve existing usercopy and Samsung PM paths; separate kernel transport.
No installation, radio activation, reboot or full kernel build.
"""
import difflib, hashlib, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OUT=Path.home()/'soc-project/linux510-out-base'
LOG='e850-wlbt-firmware-20261212-155924-6atl6bfy.log'
LOG_SHA='cee71ce0bbb3618091ea5e28567b999c5226d452854ba8c91c4f1ec73b54c08d'
FW=OUT/'r3-wlbt-firmware-3zdk8gm5/wlbt-firmware-host-only.tar.gz'
FW_SHA='775450bb074237ac2577fee11a8a8143258d465a0b5ca5617e79ba273df56c7c'
VENDOR_SHA='083e38d1eb4d6907951af5314d3362b80d5cfc9e70077d0ec5e55711dc7155e1'
LP_SHA='a3fc715e2cec6396af53d0771930f55e2df52186ffdd941f5685e0dd1284cd3f'
EVID='e850-r3-integration-20261209-134150-bf2663.zip'
EVID_SHA='104c3c102cd105ea153ea61f36262471d3ba4b91b09e04db6012672eea1928f9'
HELPER='e850-ethernet-pair-build.py'
HELPER_SHA='a464091f3e30d1bd2c3375cc591742009dea3884d18d63ad8737bfe8debd3d7f'
REL='5.10.157-debian-r3-g3b6b9ca51034-dirty'
VERMAGIC=REL+' SMP preempt mod_unload modversions aarch64'
BT='drivers/misc/samsung/scsc_bt'
KEY='CONFIG_SCSC_BT_BLUEZ'
HCI={'hci_register_dev','hci_unregister_dev','hci_recv_frame'}
CAP=64*1024*1024
FAIL='e850-wlbt-bluez-20261212-161113-3uof21r_.log'
FAIL_SHA='bcc501376075c5456270358a1ff8456cc8ff63a48b9ab93cf0244e8101cad287'
WORK='r3-wlbt-bluez-l00mkaz4'
SOURCE_HASHES={
    BT+'/Kconfig':'02a86d6e92217da476a47333489db52c58d9ef2c7112710b67dff54152f71a13',
    BT+'/Makefile':'fc82af5919d9a93666ea216eeb60adaea704824d4ea4ddb7f2e3c0f2d56c43fb',
    BT+'/scsc_bluez.c':'070cb7234ff5477b8c3a02de7f406319cb946a740c1415d42dc8be738119fce7',
    BT+'/scsc_bt_module.c':'581da3f8b068b18e1dc963f3369316f49eb6c6ee4f277a657943d6c254a74819',
    BT+'/scsc_bt_priv.h':'ae96af41e6ef2272da6e388659472bf81b36fc6581ac046c6a3c33f1bdb1287b'}
REFS=[BT+'/Kconfig',BT+'/Makefile',BT+'/scsc_bt_module.c',BT+'/scsc_bt_priv.h']

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,cap=CAP):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=cap,'Missing/unsafe input '+str(p));return p.read_bytes()
def checked(p,h,cap=CAP):
    b=read(p,cap);need(sha(b)==h,'Identity differs '+str(p));return b
def helper(path):
    b=checked(path,HELPER_SHA,1024*1024);m=types.ModuleType('verified_host_build');m.__file__=str(path);exec(compile(b,str(path),'exec'),m.__dict__);return m

def prior(raw):
    need(sha(raw)==LOG_SHA,'WLBT recovery log differs');s=raw.decode().splitlines()
    need('GPT_LP_VENDOR_EXTENTS_WITHIN_CAPTURED_PREFIX_PASS [[1706500096, 314572800]]' in s and 'LP_METADATA_SHA256 '+LP_SHA in s and 'VENDOR_COPY_SHA256 314572800 '+VENDOR_SHA in s and 'FIRMWARE_NAMES ["mx140.bin"]' in s and 'HCF_COUNT 6' in s and 'REGDB_PRESENT True' in s and "FIRMWARE_FAMILY_MARKERS mx140.bin ['S612_E3830_C4_Y19W51A']" in s,'Prior extraction evidence incomplete')
    need(any(l.startswith('WLBT_FIRMWARE_HOST_CANDIDATE_READY_NOT_FOR_INSTALL ') and l.endswith(' SHA256='+FW_SHA) for l in s) and s[-2]=='HOST_ONLY_COMPLETE; RF/firmware ABI and Debian Bluetooth HCI/runtime unverified' and not any(l.startswith('STOP:') for l in s),'Prior firmware recovery not established')

def firmware(raw,expected=FW_SHA):
    need(sha(raw)==expected,'Firmware tar identity differs')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
        ms=t.getmembers();names=[m.name for m in ms]
        need(2<=len(ms)<=513 and len(names)==len(set(names)) and 'manifest.json' in names and all(m.isfile() and 0<m.size<=16*1024*1024 for m in ms) and sum(m.size for m in ms)<=CAP,'Unsafe firmware tar inventory')
        need(all(n=='manifest.json' or (n.startswith('vendor/etc/wifi/') and all(re.fullmatch(r'[A-Za-z0-9_.+-]+',x) and x not in ('.','..') for x in n.split('/'))) for n in names),'Unsafe firmware path')
        mf=json.load(t.extractfile('manifest.json'));need(mf['kind']=='HOST_ONLY_NOT_FOR_INSTALL' and mf['runtime']=='NOT_RUN' and mf['vendor_sha256']==VENDOR_SHA and mf['lp_metadata_sha256']==LP_SHA and mf['firmware_names']==['mx140.bin'] and mf['hcf_count']==6 and mf['regdb_present'] is True and set(names)==set(mf['files'])|{'manifest.json'},'Firmware manifest differs')
        f={n:t.extractfile(n).read() for n in mf['files']}
    need(all([len(b),sha(b)]==mf['files'][n] for n,b in f.items()),'Firmware member identity differs')
    need(len([n for n in f if n.endswith('.hcf')])==6 and 'vendor/etc/wifi/slsi_reg_database.bin' in f and b'S612_E3830_C4_Y19W51A' in f['vendor/etc/wifi/mx140.bin'],'Firmware family/HCF/regdb differs')
    return mf

def config(raw):
    d={}
    for l in raw.decode().splitlines():
        if l.startswith('CONFIG_') and '=' in l:k,v=l.split('=',1)
        elif l.startswith('# CONFIG_') and l.endswith(' is not set'):k,v=l[2:-11],'n'
        else:continue
        need(k not in d,'Duplicate config '+k);d[k]=v
    return d

def config_gate(raw):
    d=config(raw)
    for k,v in {'CONFIG_BT':'y','CONFIG_MODULES':'y','CONFIG_MODVERSIONS':'y','CONFIG_SCSC_CORE':'m','CONFIG_SCSC_PLATFORM':'m','CONFIG_SCSC_WLAN':'m','CONFIG_SCSC_BT':'m',KEY:'n'}.items():need(d.get(k)==v,'Baseline config differs '+k)

def config_delta(old,new):
    config_gate(old);a,b=config(old),config(new)
    diff={k:(a.get(k,'n'),b.get(k,'n')) for k in a.keys()|b.keys() if a.get(k,'n')!=b.get(k,'n')}
    need(diff=={KEY:('n','m')},'Unexpected Kconfig delta: '+repr(diff)[:1800])

def scope(paths):
    # Kconfig/default-config/docs may refer to the option; executable/shared
    # source outside this one driver is an unresolved ABI/closure dependency.
    need(paths and len(paths)<=256 and len(paths)==len(set(paths)),'Unexpected option reference inventory')
    allowed=[];outside=[]
    for n in paths:
        need(not n.startswith('/') and all(x not in ('','.','..') for x in n.split('/')),'Unsafe reference path')
        if n.startswith(BT+'/'):allowed.append(n)
        elif Path(n).name.startswith('Kconfig') or n.startswith(('Documentation/','arch/arm64/configs/')):pass
        else:outside.append(n)
    need(not outside,'BLUEZ option affects source outside BT subtree: '+repr(outside))
    need(any(n.endswith(('.c','.h','Makefile','Kbuild')) for n in allowed),'No scoped executable BlueZ implementation found')

def source_contract(b,tree,note):
    paths=b.git(tree,'grep','-l','-w','-e','SCSC_BT_BLUEZ','-e',KEY,'--').decode().splitlines()
    note('BLUEZ_OPTION_REFERENCES '+json.dumps(paths));scope(paths)
    hci=b.git(tree,'grep','-l','-w','-e','hci_register_dev','-e','hci_recv_frame','--',BT).decode().splitlines()
    need(hci and all(n.startswith(BT+'/') for n in hci),'No HCI implementation in scoped driver')
    for n in sorted(set(paths+hci)):
        p=tree/n;need(p.resolve()==tree.resolve()/n,'Redirected source '+n);note('SOURCE '+n+' '+sha(read(p,4*1024*1024)))
    return paths,hci

def symbols(raw):
    rows={}
    for l in raw.decode().splitlines():
        f=l.split();need(len(f) in (4,5) and re.fullmatch(r'0x[0-9a-fA-F]{8}',f[0]) and f[1] not in rows,'Malformed/duplicate export row');rows[f[1]]=(int(f[0],16),f[2],tuple(f[3:]))
    return rows

def own(s):return s==BT+'/scsc_bt' or s=='scsc_bt' or s.endswith('/'+BT+'/scsc_bt')
def split_exports(raw):
    rows=symbols(raw);old={k:(v[0],v[2]) for k,v in rows.items() if own(v[1])}
    need(set(old)=={'scsc_bt_audio_get_paddr_buf','scsc_bt_audio_register','scsc_bt_audio_unregister','scsc_bt_audio_get_rate'},'Original Bluetooth export contract differs')
    need(all(k in rows and rows[k][1]=='vmlinux' for k in HCI),'Built-in HCI exports absent')
    return rows,old,b''.join(l for l in raw.splitlines(keepends=True) if not own(l.split()[2].decode()))
def check_exports(raw,old):
    rows=symbols(raw);need(all(own(v[1]) for v in rows.values()) and {k:(v[0],v[2]) for k,v in rows.items()}==old,'Bluetooth export ABI differs')
def imports(raw,rows,require_hci):
    seen={};owners=set()
    for l in raw.decode().splitlines():
        f=l.split();need(len(f)==2 and re.fullmatch(r'0x[0-9a-fA-F]+',f[0]) and f[1] not in seen,'Malformed/duplicate import');name=f[1];v=int(f[0],16);need(name in rows and rows[name][0]==v and not own(rows[name][1]),'Import CRC/owner differs '+name);seen[name]=v
        owner=rows[name][1]
        if owner!='vmlinux':owners.add(Path(owner).name.replace('-','_'))
    need('module_layout' in seen and (not require_hci or HCI<=seen.keys()),'Missing module layout or native HCI register/receive/unregister imports');return seen,owners

def depnames(s):return set(n.replace('-','_') for n in s.split(',') if n)
def closure(graph,roots,override=None):
    mods=graph['modules'];built=set(graph['builtin']);done=set();active=set();order=[];override=override or {}
    def visit(n):
        if n in built or n in done:return
        need(n not in active and n in mods,'Dependency missing/cycle '+n);active.add(n)
        for k in override.get(n,mods[n]['depends']):visit(k)
        active.remove(n);done.add(n);order.append(n)
    for n in roots:visit(n)
    return order

def evidence(raw):
    need(sha(raw)==EVID_SHA,'STEP48 evidence differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None,'STEP48 CRC');cfg=z.read('build/config.txt');sym=z.read('build/Module.symvers');g=json.loads(z.read('module-graph.json'))
    config_gate(cfg);need(len(g['modules'])==144 and all(n in g['modules'] for n in ('scsc_bt','scsc_wlan','scsc_mx','scsc_platform_mif')),'Baseline module graph differs');return cfg,sym,g

def package(dst,files,meta):
    need('manifest.json' not in files and 'authorized' not in files,'Reserved package name');data=dict(files);data['manifest.json']=(json.dumps(dict(meta,files={n:[len(b),sha(b)] for n,b in files.items()}),sort_keys=True,indent=2)+'\n').encode()
    with tarfile.open(dst,'x:gz',format=tarfile.USTAR_FORMAT) as t:
        for n,b in data.items():i=tarfile.TarInfo(n);i.size=len(b);i.mode=0o600;t.addfile(i,io.BytesIO(b))
    with tarfile.open(dst,'r:gz') as t:need(len(t.getmembers())==len(data) and set(t.getnames())==set(data) and all(t.extractfile(n).read()==b for n,b in data.items()),'Candidate tar roundtrip')


def prior_stop(raw,work):
    need(sha(raw)==FAIL_SHA,'Exact previous STOP log differs')
    s=raw.decode();ls=s.splitlines()
    need(ls[0]=='RETAINED_FIRMWARE_AND_BT_BASELINE_PASS' and ls.count('BUILD_RC=0')==1 and ls.count('WORK '+str(work))==1,'Previous workspace/result differs')
    need(ls[-2:]==["STOP: Unexpected Kconfig delta: {'CONFIG_SCSC_BT_BLUEZ': ('n', 'm')}",'RESULT '+str(P/FAIL)],'Unexpected previous failure')
    need([x for x in ls if x.startswith('BLUEZ_OPTION_REFERENCES ')]==['BLUEZ_OPTION_REFERENCES '+json.dumps(REFS)],'Previous option scope differs')
    need([x for x in ls if x.startswith('SOURCE ')]==['SOURCE '+n+' '+v for n,v in SOURCE_HASHES.items()],'Previous source records differ')
    builds=[x for x in ls if x.startswith('BUILD [')]
    need(len(builds)==1 and builds[0].endswith("'olddefconfig']"),'Previous build phase differs')
    return s.split('BUILD_LOG_TAIL\n',1)[1].split('\nSTOP:',1)[0].rstrip('\n')

def assert_source_hashes(tree):
    need(tree.is_dir() and not tree.is_symlink(),'Unsafe source tree')
    result={}
    for n,h in SOURCE_HASHES.items():
        p=tree/n;need(p.resolve()==tree.resolve()/n,'Redirected source '+n);result[n]=checked(p,h,4*1024*1024)
    return result

def option_type(raw):
    s=raw.decode();blocks=re.findall(r'(?ms)^[ \t]*(?:menu)?config SCSC_BT_BLUEZ[ \t]*\n(.*?)(?=^[ \t]*(?:menu)?config |^[ \t]*endmenu\b|\Z)',s)
    need(len(blocks)==1 and re.search(r'(?m)^[ \t]*(?:tristate|def_tristate)\b',blocks[0]),'Actual BlueZ option is not the expected tristate')

def c_module_aware(raw):
    # With a tristate=m, Kconfig defines CONFIG_*_MODULE, not CONFIG_*.
    # Normalize ONLY plain preprocessor presence tests for this option;
    # do not redefine the generated config or change explicit builtin/module tests.
    s=raw.decode();out=[];changed=0
    for line in s.splitlines(keepends=True):
        pat=r'(?m)^([ \t]*#[ \t]*)(ifdef|ifndef)([ \t]+)'+KEY+r'(?=[ \t]*(?://|/\*|\r?$))'
        def sub(m):
            nonlocal changed
            changed+=1;check='defined('+KEY+') || defined('+KEY+'_MODULE)'
            if m[2]=='ifndef':check='!('+check+')'
            return m[1]+'if '+check
        line=re.sub(pat,sub,line)
        # Single-line defined(KEY) tests are equivalent to a feature-presence
        # check for the composite module. Already module-aware expressions stay.
        if re.match(r'^[ \t]*#[ \t]*(?:if|elif)\b',line) and KEY+'_MODULE' not in line:
            def presence(m):
                nonlocal changed
                changed+=1;return '(defined('+KEY+') || defined('+KEY+'_MODULE))'
            line=re.sub(r'\bdefined\s*\(\s*'+KEY+r'\s*\)|\bdefined[ \t]+'+KEY+r'\b',presence,line)
        # Reject unsupported bare uses, e.g. #if CONFIG_KEY or a continued
        # #ifdef line. This is not a general C rewriter.
        if re.match(r'^[ \t]*#[ \t]*(?:if|elif|ifdef|ifndef)\b',line):
            rest=re.sub(r'\b(?:IS_ENABLED|IS_REACHABLE|IS_BUILTIN|IS_MODULE)\s*\(\s*'+KEY+r'\s*\)','',line)
            rest=re.sub(r'\bdefined\s*\(\s*'+KEY+r'\s*\)|\bdefined[ \t]+'+KEY+r'\b','',rest) if KEY+'_MODULE' in line else rest
            rest=re.split(r'//|/\*',rest,1)[0]
            need(not re.search(r'\b'+KEY+r'\b',rest),'Unreviewed bare BlueZ preprocessor condition: '+line.strip()[:160])
        out.append(line)
    return ''.join(out).encode(),changed

def make_module_aware(raw):
    # Normal Kbuild obj-/composite-$(CONFIG...) and make ifdef work for m.
    # If the exact vendor file uses a simple comparison against y, make
    # that feature-presence check explicit for both y and m.
    s=raw.decode();changed=0;out=[]
    for line in s.splitlines(keepends=True):
        def fix(m):
            nonlocal changed
            changed+=1
            return m[1]+('ifneq' if m[2]=='ifeq' else 'ifeq')+' ($(filter y m,$('+KEY+')),)' + m[3]
        line=re.sub(r'^([ \t]*)(ifeq|ifneq)[ \t]*\([ \t]*\$\('+KEY+r'\)[ \t]*,[ \t]*y[ \t]*\)([ \t]*(?:#[^\r\n]*)?)(?=\r?$)',fix,line)
        # Other comparison syntaxes are not silently rewritten.
        if re.match(r'^[ \t]*(?:ifeq|ifneq)\b',line) and KEY in line:
            need('$(filter y m,$('+KEY+'))' in line or re.search(r',\s*m\s*\)',line) or re.search(r',\s*\)',line),'Unreviewed BlueZ Makefile conditional: '+line.strip()[:160])
        out.append(line)
    return ''.join(out).encode(),changed

def source_edits(original):
    option_type(original[BT+'/Kconfig']);edits={}
    for n in (BT+'/scsc_bt_module.c',BT+'/scsc_bt_priv.h',BT+'/Makefile'):
        raw=original[n];new,count=(make_module_aware if n.endswith('/Makefile') else c_module_aware)(raw)
        if count:
            need(new!=raw,'Empty option normalization');edits[n]=new
        else:need(new==raw,'Unexpected source transform')
    return edits

def source_clean(b,tree,delta,edits):
    need(b.git(tree,'rev-parse','HEAD').decode().strip()==b.HEAD,'Resume source HEAD differs')
    need(b.git(tree,'diff','--cached','--no-ext-diff','--no-textconv','--binary','HEAD')==delta,'Resume source index differs')
    actual=b.git(tree,'diff','--name-only','-z').decode().split('\0');need(actual[-1]=='' and set(actual[:-1])==set(edits),'Unexpected unstaged source changes')
    for n,v in edits.items():need(read(tree/n,4*1024*1024)==v,'Resume source changed '+n)
    need(not b.git(tree,'ls-files','--others','--exclude-standard').strip(),'Unexpected untracked source')


FAIL2='e850-wlbt-bluez-resume-20261212-162407-7ngzehei.log'
FAIL2_SHA='4708aeb1c7a901da344cd674546599f4df3e62c32bf129754ccd4b322977dcf1'
BLUEZ=BT+'/scsc_bluez.c'
EDIT_SHA={BT+'/scsc_bt_module.c':'e1223d7867bdcec3aea8498e9438353af5ace3e5db022cee8f819046e4235056',BT+'/scsc_bt_priv.h':'4aff54ce614cace7a9ef93895d63e9301d7a941b361d59bb695cc5485293b9f2'}
OLD_HEADER=b'#include <linux/wakelock.h>'


def compile_stop(raw,work):
    need(sha(raw)==FAIL2_SHA,'Exact previous compile STOP log differs')
    lines=raw.decode().splitlines()
    need(lines[0]=='RETAINED_FIRMWARE_AND_BT_BASELINE_PASS' and lines.count('RESUME_WORK '+str(work))==1,'Unexpected previous workspace')
    need([l for l in lines if l.startswith('BUILD_RC=')]==['BUILD_RC=0','BUILD_RC=2'],'Unexpected previous build results')
    need('BT_BLUEZ_EXISTING_OLDDEFCONFIG_M_PASS; no olddefconfig rerun' in lines and 'MODULE_AWARE_SOURCE_CHANGE_COUNT 2' in lines,'Previous source/config gate absent')
    need([l for l in lines if l.startswith('MODULE_AWARE_SOURCE ')]==['MODULE_AWARE_SOURCE '+n+' '+SOURCE_HASHES[n]+' -> '+h for n,h in EDIT_SHA.items()],'Previous source edits differ')
    builds=[l for l in lines if l.startswith('BUILD [')]
    need(len(builds)==2 and builds[0].endswith("'modules_prepare']") and ('M='+str(work/'vendor-src'/BT)) in builds[1] and builds[1].endswith("'modules']"),'Previous build phases differ')
    need(lines[-2:]==['STOP: Build failed; retained '+str(work/'build.log'),'RESULT '+str(P/FAIL2)],'Previous STOP differs')
    tail=raw.split(b'BUILD_LOG_TAIL\n',1)[1].split(b'\nSTOP:',1)[0]
    want=(str(work/'vendor-src'/BLUEZ)+":24:10: fatal error: 'linux/wakelock.h' file not found").encode()
    need(len(tail)==12000 and want in tail and OLD_HEADER in tail and b'1 error generated.' in tail,'Exact missing-header evidence absent')
    return tail


def c_tokens(raw):
    # Splice physical lines as C does before recognizing comments. Mask strings,
    # char literals and comments. No macro expansion or general C parsing.
    s=raw.decode('utf-8');s=re.sub(r'\\\r?\n','',s)
    pat=r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\x27(?:\\.|[^\x27\\])*\x27'
    return re.sub(pat,lambda m: ' '+('\n'*m[0].count('\n')),s,flags=re.S)


def unused_header_fix(raw,related):
    # The one exact observed include; do NOT invent a compatibility header.
    lines=raw.splitlines(keepends=True)
    need(len(lines)>=24 and lines[23].rstrip(b'\r\n')==OLD_HEADER,'Observed include anchor differs')
    need(sum(l.rstrip(b'\r\n')==OLD_HEADER for l in lines)==1,'Unexpected legacy header include count')
    new=b''.join(lines[:23]+lines[24:])
    legacy=r'\b(?:wake_lock\w*|wake_unlock\w*|wakelock\w*|WAKE_LOCK\w*|has_wake_lock\w*|WAKELOCK\w*)\b'
    hits=[]
    for n,data in dict(related,**{BLUEZ:new}).items():
        tokens=c_tokens(data)
        words=sorted(set(re.findall(legacy,tokens)))
        # Detect a second include independent of the lexical masking pass.
        if re.search(rb'(?m)^\s*#\s*include\s*[<"]linux/wakelock\.h[>"]',data):words.append('legacy header include')
        if re.search(r"\b(?:wake|wakelock)\w*\s*##|##\s*(?:lock|unlock)\b",tokens):words.append("possible legacy token paste")
        if words:hits.append((n,words))
    need(not hits,'Legacy wake-lock usage needs explicit lifecycle review: '+repr(hits)[:1600])
    return new


def add_source(tree,n,files):
    need(all(re.fullmatch(r'[A-Za-z0-9_.+-]+',x) and x not in ('.','..') for x in n.split('/')),'Unsafe source path '+n)
    p=tree/n;need(p.resolve()==tree.resolve()/n,'Redirected source '+n)
    raw=read(p,2*1024*1024);need(sum(len(x) for x in files.values())+len(raw)<=8*1024*1024,'Source closure exceeds bound')
    files['source/'+n]=raw;return raw


def collect_source(b,tree,files):
    names=b.git(tree,'ls-files','-z','--',BT).decode().split('\0');need(names[-1]=='' and len(names)<150,'Unexpected BT source inventory')
    bt={}
    for n in names[:-1]:
        if n.endswith(('.c','.h')) or Path(n).name in ('Makefile','Kconfig','Kbuild'):
            need(n.startswith(BT+'/'),'Unexpected BT path '+n);bt[n]=add_source(tree,n,files)
    need(set(SOURCE_HASHES)<=bt.keys(),'Missing required BT sources')
    for n in ('include/linux/pm_wakeup.h','include/linux/pm_wakeirq.h','include/linux/pm.h','include/net/bluetooth/hci_core.h','include/net/bluetooth/hci.h','include/net/bluetooth/bluetooth.h'):
        if (tree/n).is_file():add_source(tree,n,files)
    return bt



PM_ZIP='e850-wlbt-bluez-pm-20261212-163708-u72a6tnb.zip'
PM_SHA='9767799e435c2865c881fd13b8ea0f7f44b4e23e70b9704a0b938cd0629a3656'
SOURCE_PREFIX='source/'
def actual_pm(raw):
    need(sha(raw)==PM_SHA,'Actual PM evidence differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(len(z.namelist())==20 and len(set(z.namelist()))==20 and z.testzip() is None,'PM ZIP inventory/CRC differs')
        mf=json.loads(z.read('manifest.json'))
        need(mf['rc']==1 and mf['kind']=='PRIVATE_HOST_EVIDENCE' and set(z.namelist())==set(mf['files'])|{'manifest.json'},'PM manifest differs')
        data={n:z.read(n) for n in mf['files']}
        need(all([len(v),sha(v)]==mf['files'][n] for n,v in data.items()),'PM member identity differs')
    need(b'RETAINED_MODULES_PREPARE_AND_BLUEZ_M_PASS; no rerun' in data['session.log'] and b'STOP: Legacy wake-lock usage needs explicit lifecycle review' in data['session.log'],'PM STOP differs')
    return data

def once_text(s,a,b):
    need(s.count(a)==1,'Source anchor differs: '+a[:100]);return s.replace(a,b,1)

def append_arg(s,name,new_name,param):
    # Exact source is hash pinned. Only calls/signatures in that source.
    pat=re.compile(r'\b'+re.escape(name)+r'\s*\(')
    matches=list(pat.finditer(s))
    need(matches,'Missing function '+name)
    count=0
    for m in reversed(matches):
        i=m.end();depth=1
        while i<len(s) and depth:
            if s[i]=='(':depth+=1
            elif s[i]==')':depth-=1
            i+=1
        need(depth==0,'Unbalanced function '+name)
        body=s[m.end():i-1]
        decl=bool(re.search(r'\b(?:char\s+__user\s*\*buf|struct file\s*\*file)',body))
        s=s[:m.start()]+new_name+'('+body+', '+(param if decl else 'kernel_buffer')+')'+s[i:]
        count+=1
    return s,count

def shm_transform(raw):
    s=raw.decode()
    # The existing user fops keep usercopy. Explicit kernel-only entrypoints
    # select memcpy on their own internal buffers; no address-limit changes.
    ns=['scsc_iq_report_evt_read','scsc_hci_evt_read','scsc_hci_evt_error_read',
        'scsc_acl_read','scsc_acl_credit','scsc_bt_shm_h4_read_continue',
        'scsc_bt_shm_h4_read_iq_report_evt','scsc_bt_shm_h4_read_hci_evt',
        'scsc_bt_shm_h4_acl_start_copy','scsc_bt_shm_h4_read_acl_data',
        'scsc_bt_shm_h4_read_acl_credit','scsc_bt_shm_h4_queue_sync_helper',
        'scsc_bt_shm_h4_read','scsc_bt_shm_h4_write']
    for n in ns:
        dest=n+'_buffer' if n in ns[-3:] else n
        s,count=append_arg(s,n,dest,'bool kernel_buffer')
        need(count==CALL_COUNTS[n],'Unexpected call count '+n)
    for n in ns[-3:]:
        s=once_text(s,'ssize_t '+n+'_buffer(', 'static ssize_t '+n+'_buffer(')
    for old,new,want in [('copy_to_user','scsc_copy_out',7),('copy_from_user','scsc_copy_in',1)]:
        pat=r'\b'+old+r'\('
        need(len(re.findall(pat,s))==want,'Unexpected usercopy count')
        s=re.sub(pat,new+'(kernel_buffer, ',s)
    s=once_text(s,'struct hci_credit_entry {',COPY_HELPERS+'\nstruct hci_credit_entry {')
    # Preserve the externally visible old queue helper and existing fops.
    s=once_text(s,'unsigned scsc_bt_shm_h4_poll(',TRANSPORT_WRAPPERS+'\nunsigned scsc_bt_shm_h4_poll(')
    return s.encode()

COPY_HELPERS=r"""/* Distinct internal and userspace buffers; preserve normal usercopy. */
static unsigned long scsc_copy_out(bool kernel_buffer, void __user *dst,
                                  const void *src, size_t len)
{
    if (!kernel_buffer)
        return copy_to_user(dst, src, len);
    memcpy((void __force *)dst, src, len);
    return 0;
}
static unsigned long scsc_copy_in(bool kernel_buffer, void *dst,
                                 const void __user *src, size_t len)
{
    if (!kernel_buffer)
        return copy_from_user(dst, src, len);
    memcpy(dst, (const void __force *)src, len);
    return 0;
}
"""
TRANSPORT_WRAPPERS=r"""ssize_t scsc_bt_shm_h4_queue_sync_helper(char __user *buf, size_t len)
{
    return scsc_bt_shm_h4_queue_sync_helper_buffer(buf, len, false);
}
ssize_t scsc_bt_shm_h4_read(struct file *file, char __user *buf,
                            size_t len, loff_t *offset)
{
    return scsc_bt_shm_h4_read_buffer(file, buf, len, offset, false);
}
ssize_t scsc_bt_shm_h4_write(struct file *file, const char __user *buf,
                             size_t len, loff_t *offset)
{
    return scsc_bt_shm_h4_write_buffer(file, buf, len, offset, false);
}
#if defined(CONFIG_SCSC_BT_BLUEZ) || defined(CONFIG_SCSC_BT_BLUEZ_MODULE)
ssize_t scsc_bt_shm_h4_kernel_read(struct file *file, char *buf, size_t len)
{
    return scsc_bt_shm_h4_read_buffer(file, (char __force __user *)buf,
                                      len, NULL, true);
}
ssize_t scsc_bt_shm_h4_kernel_write(const char *buf, size_t len)
{
    return scsc_bt_shm_h4_write_buffer(NULL, (const char __force __user *)buf,
                                       len, NULL, true);
}
#endif
"""
PROTOS=r"""#if defined(CONFIG_SCSC_BT_BLUEZ) || defined(CONFIG_SCSC_BT_BLUEZ_MODULE)
ssize_t scsc_bt_shm_h4_kernel_read(struct file *file, char *buf, size_t len);
ssize_t scsc_bt_shm_h4_kernel_write(const char *buf, size_t len);
#endif
"""
MAIN_ENTRY=r"""#if defined(CONFIG_SCSC_BT_BLUEZ) || defined(CONFIG_SCSC_BT_BLUEZ_MODULE)
static int __init scsc_bt_composite_init(void)
{
    int ret = slsi_bluez_init();
    if (ret)
        return ret;
    ret = scsc_bt_module_init();
    if (ret)
        slsi_bluez_exit();
    return ret;
}
static void __exit scsc_bt_composite_exit(void)
{
    slsi_bluez_exit();
    scsc_bt_module_exit();
}
module_init(scsc_bt_composite_init);
module_exit(scsc_bt_composite_exit);
#else
module_init(scsc_bt_module_init);
module_exit(scsc_bt_module_exit);
#endif"""

CALL_COUNTS={'scsc_iq_report_evt_read': 3, 'scsc_hci_evt_read': 4, 'scsc_hci_evt_error_read': 3, 'scsc_acl_read': 3, 'scsc_acl_credit': 3, 'scsc_bt_shm_h4_read_continue': 2, 'scsc_bt_shm_h4_read_iq_report_evt': 2, 'scsc_bt_shm_h4_read_hci_evt': 2, 'scsc_bt_shm_h4_acl_start_copy': 3, 'scsc_bt_shm_h4_read_acl_data': 2, 'scsc_bt_shm_h4_read_acl_credit': 2, 'scsc_bt_shm_h4_queue_sync_helper': 2, 'scsc_bt_shm_h4_read': 1, 'scsc_bt_shm_h4_write': 1}
BRIDGE='\nstatic DEFINE_MUTEX(bluez_state_lock);\nstatic struct device *dev_ref;\nstatic const struct file_operations *bt_fs;\nstatic struct hci_dev *hdev;\nstatic struct work_struct lifecycle_work;\nstatic struct work_struct read_work;\nstatic struct workqueue_struct *wq;\nstatic bool bluez_live, requested, registered;\nstatic bool terminate_read;\nstatic unsigned long state_generation;\nstatic unsigned long registered_generation;\nstatic u8 receive_buffer[1024];\nstatic struct file s_file;\nstatic struct platform_device *slsi_btz_pdev;\nstatic struct rfkill *btz_rfkill;\n\nextern ssize_t scsc_bt_shm_h4_kernel_read(struct file *file, char *buf, size_t len);\nextern ssize_t scsc_bt_shm_h4_kernel_write(const char *buf, size_t len);\n\nstatic const struct h4_recv_pkt scsc_recv_pkts[] = {\n    { H4_RECV_ACL, .recv = hci_recv_frame },\n    { H4_RECV_EVENT, .recv = hci_recv_frame },\n};\n\nstatic void slsi_bt_fs_read_func(struct work_struct *work)\n{\n    struct hci_dev *dev = READ_ONCE(hdev);\n    struct sk_buff *skb = NULL;\n    ssize_t ret;\n\n    while (!READ_ONCE(terminate_read) && dev) {\n        ret = scsc_bt_shm_h4_kernel_read(&s_file, (char *)receive_buffer,\n                                         sizeof(receive_buffer));\n        if (READ_ONCE(terminate_read))\n            break;\n        if (ret == -EAGAIN) {\n            msleep(10);\n            continue;\n        }\n        if (ret <= 0)\n            break;\n        skb = h4_recv_buf(dev, skb, receive_buffer, ret, scsc_recv_pkts,\n                          ARRAY_SIZE(scsc_recv_pkts));\n        if (IS_ERR(skb)) {\n            skb = NULL;\n            dev->stat.err_rx++;\n            break;\n        }\n        dev->stat.byte_rx += ret;\n    }\n    kfree_skb(skb);\n}\n\nstatic int slsi_bt_open(struct hci_dev *dev)\n{\n    const struct file_operations *fs = READ_ONCE(bt_fs);\n    int err;\n\n    if (!READ_ONCE(bluez_live) || !fs || !READ_ONCE(dev_ref))\n        return -ENODEV;\n    if (wq)\n        return -EBUSY;\n    wq = create_singlethread_workqueue("slsi_bt_bluez_wq");\n    if (!wq)\n        return -ENOMEM;\n    s_file.f_flags = O_NONBLOCK;\n    err = fs->open(NULL, NULL);\n    if (err) {\n        destroy_workqueue(wq);\n        wq = NULL;\n        return err;\n    }\n    WRITE_ONCE(terminate_read, false);\n    INIT_WORK(&read_work, slsi_bt_fs_read_func);\n    queue_work(wq, &read_work);\n    return 0;\n}\n\nstatic int slsi_bt_close(struct hci_dev *dev)\n{\n    const struct file_operations *fs = READ_ONCE(bt_fs);\n    int ret;\n\n    if (!wq)\n        return 0;\n    WRITE_ONCE(terminate_read, true);\n    cancel_work_sync(&read_work);\n    ret = fs->release(NULL, NULL);\n    destroy_workqueue(wq);\n    wq = NULL;\n    return ret;\n}\n\nstatic int slsi_bt_flush(struct hci_dev *dev)\n{\n    return 0;\n}\n\nstatic int slsi_bt_send_frame(struct hci_dev *dev, struct sk_buff *skb)\n{\n    size_t len = skb->len;\n    u8 type = hci_skb_pkt_type(skb);\n    u8 *frame;\n    ssize_t ret;\n\n    /* The existing SHM protocol handles command and ACL, not SCO. */\n    if (type != HCI_COMMAND_PKT && type != HCI_ACLDATA_PKT)\n        return -EOPNOTSUPP;\n    if (!len || len > 0xffff || !READ_ONCE(wq))\n        return -EINVAL;\n    frame = kmalloc(len + 1, GFP_ATOMIC);\n    if (!frame)\n        return -ENOMEM;\n    frame[0] = type;\n    ret = skb_copy_bits(skb, 0, frame + 1, len);\n    if (ret) {\n        kfree(frame);\n        return ret;\n    }\n    ret = scsc_bt_shm_h4_kernel_write((const char *)frame, len + 1);\n    kfree(frame);\n    if (ret < 0)\n        return ret;\n    if (ret != (ssize_t)(len + 1))\n        return -EIO;\n    dev->stat.byte_tx += len + 1;\n    if (type == HCI_COMMAND_PKT)\n        dev->stat.cmd_tx++;\n    else\n        dev->stat.acl_tx++;\n    kfree_skb(skb);\n    return 0;\n}\n\n/* Only the serialized lifecycle worker (or exit after cancel) owns hdev.\n * Never hold bluez_state_lock during HCI unregister: close enters the\n * vendor service mutex, and MX callbacks run under that mutex.\n */\nstatic void bluez_unregister(void)\n{\n    if (hdev) {\n        hci_unregister_dev(hdev);\n        hci_free_dev(hdev);\n        WRITE_ONCE(hdev, NULL);\n    }\n    WRITE_ONCE(registered, false);\n}\n\nstatic void bluez_lifecycle(struct work_struct *work)\n{\n    struct device *parent;\n    unsigned long generation;\n    bool again;\n    int ret;\n\n    do {\n        mutex_lock(&bluez_state_lock);\n        generation = state_generation;\n        parent = (bluez_live && requested && dev_ref) ?\n                 get_device(dev_ref) : NULL;\n        mutex_unlock(&bluez_state_lock);\n\n        if (hdev && (!parent || registered_generation != generation))\n            bluez_unregister();\n        if (parent && !hdev) {\n            struct hci_dev *new = hci_alloc_dev();\n\n            if (new) {\n                new->bus = HCI_VIRTUAL;\n                new->dev_type = HCI_PRIMARY;\n                SET_HCIDEV_DEV(new, parent);\n                new->open = slsi_bt_open;\n                new->close = slsi_bt_close;\n                new->flush = slsi_bt_flush;\n                new->send = slsi_bt_send_frame;\n                WRITE_ONCE(hdev, new);\n                ret = hci_register_dev(new);\n                if (ret < 0) {\n                    WRITE_ONCE(hdev, NULL);\n                    hci_free_dev(new);\n                } else {\n                    registered_generation = generation;\n                    WRITE_ONCE(registered, true);\n                }\n            }\n        }\n        if (parent)\n            put_device(parent);\n        mutex_lock(&bluez_state_lock);\n        again = generation != state_generation;\n        mutex_unlock(&bluez_state_lock);\n    } while (again);\n}\n\nvoid slsi_bt_notify_probe(struct device *dev,\n                          const struct file_operations *fs,\n                          atomic_t *error_count,\n                          wait_queue_head_t *read_wait)\n{\n    struct device *old = NULL;\n\n    mutex_lock(&bluez_state_lock);\n    if (bluez_live) {\n        old = dev_ref;\n        WRITE_ONCE(dev_ref, get_device(dev));\n        WRITE_ONCE(bt_fs, fs);\n        requested = false; /* No implicit recovery activation. */\n        state_generation++;\n        schedule_work(&lifecycle_work);\n    }\n    mutex_unlock(&bluez_state_lock);\n    if (old)\n        put_device(old);\n}\n\nvoid slsi_bt_notify_remove(void)\n{\n    struct device *old;\n\n    mutex_lock(&bluez_state_lock);\n    old = dev_ref;\n    WRITE_ONCE(dev_ref, NULL);\n    requested = false;\n    state_generation++;\n    WRITE_ONCE(terminate_read, true);\n    if (bluez_live)\n        schedule_work(&lifecycle_work);\n    mutex_unlock(&bluez_state_lock);\n    if (old)\n        put_device(old);\n}\n\nstatic int bluez_request(bool on)\n{\n    int ret = 0;\n\n    mutex_lock(&bluez_state_lock);\n    if (!bluez_live || (on && !dev_ref))\n        ret = -ENODEV;\n    else if (requested != on || (on && !READ_ONCE(registered))) {\n        requested = on;\n        state_generation++;\n        schedule_work(&lifecycle_work);\n    }\n    mutex_unlock(&bluez_state_lock);\n    return ret;\n}\n\nstatic int slsi_bt_power_control_set_param_cb(const char *buffer,\n                                               const struct kernel_param *kp)\n{\n    u32 value;\n    int ret = kstrtou32(buffer, 0, &value);\n\n    if (ret)\n        return ret;\n    if (value > 1)\n        return -EINVAL;\n    return bluez_request(value != 0);\n}\nstatic int slsi_bt_power_control_get_param_cb(char *buffer,\n                                               const struct kernel_param *kp)\n{\n    return sprintf(buffer, "%u\\n", READ_ONCE(registered) ? 1 : 0);\n}\nstatic struct kernel_param_ops slsi_bt_power_control_ops = {\n    .set = slsi_bt_power_control_set_param_cb,\n    .get = slsi_bt_power_control_get_param_cb,\n};\nmodule_param_cb(power_control, &slsi_bt_power_control_ops, NULL, S_IRUGO | S_IWUSR);\nMODULE_PARM_DESC(power_control, "Explicit BlueZ registration request");\n\nstatic int btz_rfkill_set(void *data, bool blocked)\n{\n    if (blocked && !READ_ONCE(bluez_live))\n        return 0;\n    return bluez_request(!blocked);\n}\nstatic const struct rfkill_ops btz_rfkill_ops = {\n    .set_block = btz_rfkill_set,\n};\n\nint slsi_bluez_init(void);\nvoid slsi_bluez_exit(void);\n\nint slsi_bluez_init(void)\n{\n    int ret;\n\n    INIT_WORK(&lifecycle_work, bluez_lifecycle);\n    slsi_btz_pdev = platform_device_alloc("scsc-bluez", -1);\n    if (!slsi_btz_pdev)\n        return -ENOMEM;\n    ret = platform_device_add(slsi_btz_pdev);\n    if (ret)\n        goto put_pdev;\n    btz_rfkill = rfkill_alloc("scsc-bluez-rfkill", &slsi_btz_pdev->dev,\n                              RFKILL_TYPE_BLUETOOTH, &btz_rfkill_ops, NULL);\n    if (!btz_rfkill) {\n        ret = -ENOMEM;\n        goto del_pdev;\n    }\n    rfkill_init_sw_state(btz_rfkill, true);\n    ret = rfkill_register(btz_rfkill);\n    if (ret)\n        goto destroy_rfkill;\n    WRITE_ONCE(bluez_live, true);\n    return 0;\n\ndestroy_rfkill:\n    rfkill_destroy(btz_rfkill);\ndel_pdev:\n    platform_device_del(slsi_btz_pdev);\nput_pdev:\n    platform_device_put(slsi_btz_pdev);\n    return ret;\n}\n\nvoid slsi_bluez_exit(void)\n{\n    struct device *old;\n\n    mutex_lock(&bluez_state_lock);\n    WRITE_ONCE(bluez_live, false);\n    requested = false;\n    old = dev_ref;\n    WRITE_ONCE(dev_ref, NULL);\n    state_generation++;\n    mutex_unlock(&bluez_state_lock);\n    rfkill_unregister(btz_rfkill);\n    cancel_work_sync(&lifecycle_work);\n    bluez_unregister();\n    rfkill_destroy(btz_rfkill);\n    platform_device_unregister(slsi_btz_pdev);\n    if (old)\n        put_device(old);\n}\n'

def source_updates(data):
    base=SOURCE_PREFIX+BT+'/'
    def old(n):return data[base+n]
    a=old('scsc_bluez.c').decode()
    need(a.count('#include <linux/wakelock.h>\n')==1 and 'wake_lock(' not in a,'Unexpected legacy API use')
    need(a.count('module_init(slsi_bluez_init);')==1 and a.count('module_exit(slsi_bluez_exit);')==1,'Unexpected BlueZ entrypoints')
    need('HCI_PRIMARY' in data['source/include/net/bluetooth/hci.h'].decode(),'Native HCI primary type absent')
    a=a.replace('#include <linux/wakelock.h>\n','#include <linux/mutex.h>\n#include <linux/workqueue.h>\n',1)
    cut=a.index('static struct hci_dev')
    a=a[:cut]+BRIDGE
    m=old('scsc_bt_module.c').decode()
    m=once_text(m,'module_init(scsc_bt_module_init);\nmodule_exit(scsc_bt_module_exit);',MAIN_ENTRY)
    h=old('scsc_bt_priv.h').decode()
    h=once_text(h,'void slsi_bt_notify_remove(void);','void slsi_bt_notify_remove(void);\nint slsi_bluez_init(void);\nvoid slsi_bluez_exit(void);')
    sh=old('scsc_shm.h').decode()
    sh=once_text(sh,'/* ANT specific functions */',PROTOS+'\n/* ANT specific functions */')
    return {BT+'/scsc_bluez.c':a.encode(),BT+'/scsc_bt_module.c':m.encode(),BT+'/scsc_bt_priv.h':h.encode(),BT+'/scsc_shm.h':sh.encode(),BT+'/scsc_shm.c':shm_transform(old('scsc_shm.c'))}

REVIEWED_OUTPUT_SHA={'drivers/misc/samsung/scsc_bt/scsc_bluez.c': '9c3fbbaa2135fa976baef2fb58abed37c3db311c3da18a651f0116e87a9cd540', 'drivers/misc/samsung/scsc_bt/scsc_bt_module.c': 'ff59e204c39aafbd661d8424652c737e7fd9049d110733781f02202ce711e033', 'drivers/misc/samsung/scsc_bt/scsc_bt_priv.h': '1a304a04ab6613e09ff0549b0ecb49babec14ed31ad8c4a48782f8832659c7c5', 'drivers/misc/samsung/scsc_bt/scsc_shm.h': 'c7c6fc90d669ba0c0fff7448bbaecd557eefcb6275c8529b3f646645cf85274d', 'drivers/misc/samsung/scsc_bt/scsc_shm.c': '1a716c820891e26d5f3fb68252fca69c66c6c6f829ff32022c6dd85d084d27c0'}


def resume_pm(b,work,delta,cfg,filtered,files,note):
    tree=work/'vendor-src';out=work/'build';lf=work/'build.log'
    need(work.is_dir() and not work.is_symlink() and work.resolve()==OUT.resolve()/WORK and tree.resolve()==work.resolve()/'vendor-src' and out.is_dir() and out.resolve()==work.resolve()/'build','Unexpected resume workspace')
    tail=compile_stop(checked(P/FAIL2,FAIL2_SHA,32768),work)
    buildlog=read(lf,8*1024*1024);need(buildlog.endswith(tail),'Retained build.log does not match observed failure tail')
    prior_tail=prior_stop(checked(P/FAIL,FAIL_SHA,8192),work)
    prev=work/'before-bluez-resume'
    need(prev.is_dir() and not prev.is_symlink() and read(prev/'build.log').decode().rstrip('\n')==prior_tail,'Original resume backup differs')
    original=assert_source_hashes(b.S);edits=source_edits(original)
    need({n:sha(v) for n,v in edits.items()}==EDIT_SHA,'Previous normalization differs from actual log')
    source_clean(b,tree,delta,edits)
    for n,h in SOURCE_HASHES.items():need(sha(read(tree/n,4*1024*1024))==EDIT_SHA.get(n,h),'Retained source identity differs '+n)
    current=read(out/'.config');config_delta(cfg,current);need(current==read(prev/'olddefconfig.config'),'Completed configuration changed')
    checked(out/'include/config/kernel.release',b.HASHES['include/config/kernel.release'])
    need(read(out/'Module.symvers')==filtered,'Retained ABI input differs')
    auto=read(out/'include/generated/autoconf.h',4*1024*1024).decode();need(re.search(r'(?m)^#define '+KEY+r'_MODULE 1$',auto) and not re.search(r'(?m)^#define '+KEY+r'\s',auto),'Effective generated BlueZ config differs')
    for p in (tree/BT/'scsc_bt.ko',tree/BT/'Module.symvers',work/'wlbt-bluez-host-only.tar.gz'):
        need(not p.exists() and not p.is_symlink(),'Unexpected later-phase artifact '+str(p))
    need(not (tree/'include/linux/wakelock.h').exists() and not (tree/'include/linux/wakelock.h').is_symlink(),'Legacy header unexpectedly exists')
    files['previous-build.log']=buildlog
    bt=collect_source(b,tree,files);note('ACTUAL_BT_PM_HCI_SOURCE_CLOSURE '+str(len(files)))
    note('RETAINED_MODULES_PREPARE_AND_BLUEZ_M_PASS; no rerun')
    # The actual 16:37 private evidence supplied the full reviewed source set.
    captured=actual_pm(checked(P/PM_ZIP,PM_SHA,2*1024*1024))
    need(set(captured)==set(files)|{'session.log'},'Actual source closure differs from reviewed archive')
    need(all(captured[n]==v for n,v in files.items()),'Retained source/build evidence changed')
    updates=source_updates(captured)
    need({n:sha(v) for n,v in updates.items()}==REVIEWED_OUTPUT_SHA,'Reviewed output identity differs')
    # H4 header and exported helpers must exist in the real kernel tree/ABI.
    h4='drivers/bluetooth/h4_recv.h'
    h4raw=add_source(tree,h4,files)
    need(all(x in h4raw for x in (b'H4_RECV_ACL',b'H4_RECV_EVENT',b'h4_recv_buf')),'H4 receive header contract differs')
    for n in ('h4_recv_buf','hci_alloc_dev','hci_register_dev','hci_unregister_dev','hci_free_dev','hci_recv_frame','skb_copy_bits'):
        need(n in symbols(filtered) and symbols(filtered)[n][1]=='vmlinux','Required built-in HCI/transport export missing '+n)
    backup=work/'before-bluez-transport-resume';backup.mkdir()
    (backup/'build.log').write_bytes(buildlog);(backup/'candidate.config').write_bytes(current)
    patch=[]
    for n,new in updates.items():
        old=bt[n]
        (backup/Path(n).name).write_bytes(old)
        patch.extend(difflib.unified_diff(old.decode().splitlines(keepends=True),new.decode().splitlines(keepends=True),'a/'+n,'b/'+n))
    patch=''.join(patch).encode()
    (backup/'reviewed-transport.patch').write_bytes(patch)
    files['reviewed-transport.patch']=patch
    for n,new in updates.items():
        p=tree/n;need(read(p)==bt[n],'BT source changed before edit '+n)
        fd,tmp=tempfile.mkstemp(prefix='.e850-bluez-transport-',dir=p.parent)
        try:
            with os.fdopen(fd,'wb') as t:t.write(new);t.flush();os.fsync(t.fileno())
            os.chmod(tmp,p.stat().st_mode&0o777);os.replace(tmp,p)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        edits[n]=new
        files['reviewed-source/'+n]=new
        note('REVIEWED_SOURCE '+n+' '+sha(new))
    source_clean(b,tree,delta,edits)
    note('BT_BLUEZ_PM_HCI_TRANSPORT_SOURCE_READY; existing PM path retained; runtime NOT_RUN')
    return tree,out,lf,edits


def write_evidence(path,files,session,rc):
    payload=dict(files);payload['session.log']=session
    need('manifest.json' not in payload and len(payload)<=180 and sum(len(v) for v in payload.values())<=32*1024*1024,'Evidence exceeds bound')
    payload['manifest.json']=(json.dumps({'kind':'PRIVATE_HOST_EVIDENCE','rc':rc,'runtime':'NOT_RUN','files':{n:[len(v),sha(v)] for n,v in payload.items()}},sort_keys=True,indent=2)+'\n').encode()
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for n,v in payload.items():z.writestr(n,v)
    with zipfile.ZipFile(path) as z:need(z.testzip() is None and len(z.namelist())==len(payload) and set(z.namelist())==set(payload) and all(z.read(n)==v for n,v in payload.items()),'Evidence ZIP roundtrip differs')

def main():
    if len(sys.argv)!=1:raise SystemExit('Run without arguments in ordinary WSL')
    need(os.geteuid()!=0,'Do not run as root')
    result=Path(tempfile.mkdtemp(prefix='e850-wlbt-bluez-transport-'+time.strftime('%Y%m%d-%H%M%S')+'-',dir=P));logpath=result/'session.log';files={}
    with logpath.open('x',encoding='utf-8',buffering=1) as f:
        def note(s):print(s,flush=True);print(s,file=f,flush=True)
        try:
            prior(checked(P/LOG,LOG_SHA,8192));fw=checked(FW,FW_SHA);fm=firmware(fw);cfg,sym,g=evidence(checked(P/EVID,EVID_SHA,4*1024*1024));rows,oldex,filtered=split_exports(sym)
            b=helper(P/HELPER);delta=b.check_baseline();need(b.OLD/'.config'!=b.S/'.config' and read(b.OLD/'.config')==cfg and read(b.OLD/'Module.symvers')==sym,'Local baseline differs from actual STEP48')
            root=b.OLD/'module-root/lib/modules'/REL;old=g['modules']['scsc_bt'];oldko=root/old['path'];oldraw=checked(oldko,old['sha256']);need(len(oldraw)==old['bytes'],'Original BT module size differs')
            note('RETAINED_FIRMWARE_AND_BT_BASELINE_PASS')
            env=dict(os.environ,PATH=str(b.LLVM)+':'+os.environ['PATH'])
            for k in tuple(env):
                if k.startswith(('KBUILD_','KCONFIG_')) or k in ('MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','ARCH','CROSS_COMPILE','LLVM','LLVM_IAS'):env.pop(k,None)
            for k in ('make','git','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):need(shutil.which(k,path=env['PATH']) is not None,'Missing tool '+k)
            need('r450784e' in b.run(b.LLVM/'clang','--version',env=env).decode() and '14.0.7' in b.run(b.LLVM/'ld.lld','--version',env=env).decode(),'Toolchain differs')
            need(shutil.disk_usage(OUT).free>=2*1024**3,'Need at least 2 GiB free for scoped resume')
            def info(p,k):return b.run('modinfo','-F',k,p,env=env).decode().strip()
            def imp(p,hci):return imports(b.run('modprobe','--dump-modversions',p,env=env),rows,hci)
            oi,od=imp(oldko,False);need(od==depnames(info(oldko,'depends'))==set(old['depends']),'Original BT dependency metadata differs')
            need(not (HCI&oi.keys()) and info(oldko,'name')=='scsc_bt' and info(oldko,'vermagic')==VERMAGIC,'Old BT HCI/name/release differs')
            paths=source_contract(b,b.S,note)
            work=OUT/WORK;note('RESUME_WORK '+str(work))
            tree,out,lf,edits=resume_pm(b,work,delta,cfg,filtered,files,note)
            cmd=['make','-C',str(tree),'O='+str(out),*b.FLAGS]
            mod=tree/BT;b.build(cmd+['M='+str(mod),'-j2','modules'],env,lf,note);config_delta(cfg,read(out/'.config'));checked(out/'include/config/kernel.release',b.HASHES['include/config/kernel.release']);need(read(out/'Module.symvers')==filtered,'Retained symbol input changed')
            need('scsc_bluez.o' in {Path(x).name for x in read(mod/'scsc_bt.mod',1024*1024).decode().split()},'BlueZ object not linked into scsc_bt')
            ko=mod/'scsc_bt.ko';newraw=read(ko);need(sha(newraw)!=sha(oldraw),'Candidate identical to old module');check_exports(read(mod/'Module.symvers'),oldex)
            ni,nd=imp(ko,True);need(nd==depnames(info(ko,'depends')) and nd<=od,'Unexpected new Bluetooth module dependency')
            for k in ('name','vermagic','firmware','softdep','signer','sig_id','sig_key','sig_hashalgo'):need(info(ko,k)==info(oldko,k),'Module metadata differs '+k)
            hdr=b.run(b.LLVM/'llvm-readelf','-h',ko,env=env).decode();need('AArch64' in hdr and 'REL (Relocatable file)' in hdr,'Wrong ELF architecture');note('BT_BLUEZ_HCI_IMPORT_CRC_PASS '+str(len(ni))+' '+repr(sorted(HCI)))
            order=closure(g,['scsc_wlan','scsc_bt'],{'scsc_bt':sorted(nd)});mods={}
            for n in order:
                if n=='scsc_bt':continue
                v=g['modules'][n];raw=checked(root/v['path'],v['sha256']);need(len(raw)==v['bytes'],'Retained dependency size differs '+n);mods[n]=v
            source_clean(b,tree,delta,edits);assert_source_hashes(b.S)
            need(b.check_baseline()==delta and checked(FW,FW_SHA)==fw,'Original artifacts changed')
            note('WLBT_DEPENDENCY_CLOSURE_PASS '+json.dumps(order));dest=work/'wlbt-bluez-host-only.tar.gz';meta={'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','release':REL,'new_module':{'name':'scsc_bt','bytes':len(newraw),'sha256':sha(newraw),'depends':sorted(nd),'imports':len(ni),'exports':len(oldex),'signer':info(ko,'signer')},'firmware_sha256':FW_SHA,'retained_dependencies':mods,'dependency_order':order,'config_delta':{KEY:['n','m']},'resume_source_changes':{n:sha(v) for n,v in edits.items()},'rf_compatibility':'NOT_TESTED','native_hci_recovery_concurrency':'NOT_VALIDATED_DO_NOT_INSTALL','firmware_install':'NOT_AUTHORIZED','activation':'Requires reviewed target state, independent recovery, actual firmware path/identity and explicit approval; no automatic radio activation'}
            package(dest,{'scsc_bt.ko':newraw,'wlbt-firmware-host-only.tar.gz':fw,'candidate.config':read(out/'.config')},meta);note('BT_BLUEZ_HOST_BUILD_ABI_PASS '+json.dumps(meta['new_module'],sort_keys=True));note('WLBT_BLUEZ_CANDIDATE_READY_NOT_FOR_INSTALL '+str(dest)+' SHA256='+b.digest(dest));note('HOST_ONLY_COMPLETE; no board I/O or firmware loading');rc=0
        except Exception as e:
            if 'lf' in locals() and lf.is_file():
                raw=read(lf,8*1024*1024);files['current-build.log']=raw;note('BUILD_LOG_TAIL\n'+raw[-12000:].decode(errors='replace'))
            note('STOP: '+str(e));rc=1
        note('RESULT '+str(result)+'.zip')
    write_evidence(Path(str(result)+'.zip'),files,read(logpath,2*1024*1024),rc)
    return rc
if __name__=='__main__':sys.exit(main())

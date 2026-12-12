#!/usr/bin/env python3
"""Resume the actual 16:24 BlueZ missing-wakelock-header compile failure.
Only remove a proven unused legacy include. Never stub suspend protection.
No board I/O, installation, firmware load, or full kernel build.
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
    # No migration without real lifecycle evidence. Only an unused include
    # can be removed automatically; otherwise return sources in one ZIP.
    new=unused_header_fix(bt[BLUEZ],{n:v for n,v in bt.items() if n!=BLUEZ and n.endswith('.h')})
    backup=work/'before-bluez-pm-resume';backup.mkdir()
    (backup/'build.log').write_bytes(buildlog);(backup/'scsc_bluez.c').write_bytes(bt[BLUEZ]);(backup/'candidate.config').write_bytes(current)
    patch=''.join(difflib.unified_diff(bt[BLUEZ].decode().splitlines(keepends=True),new.decode().splitlines(keepends=True),'a/'+BLUEZ,'b/'+BLUEZ)).encode()
    (backup/'unused-include.patch').write_bytes(patch);files['unused-include.patch']=patch
    p=tree/BLUEZ;need(read(p)==bt[BLUEZ],'BlueZ source changed before edit')
    fd,tmp=tempfile.mkstemp(prefix='.e850-bluez-pm-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as t:t.write(new);t.flush();os.fsync(t.fileno())
        os.chmod(tmp,p.stat().st_mode&0o777);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    edits[BLUEZ]=new;source_clean(b,tree,delta,edits)
    note('UNUSED_LEGACY_WAKELOCK_INCLUDE_REMOVED '+sha(bt[BLUEZ])+' -> '+sha(new));return tree,out,lf,edits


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
    result=Path(tempfile.mkdtemp(prefix='e850-wlbt-bluez-pm-'+time.strftime('%Y%m%d-%H%M%S')+'-',dir=P));logpath=result/'session.log';files={}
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
            note('WLBT_DEPENDENCY_CLOSURE_PASS '+json.dumps(order));dest=work/'wlbt-bluez-host-only.tar.gz';meta={'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','release':REL,'new_module':{'name':'scsc_bt','bytes':len(newraw),'sha256':sha(newraw),'depends':sorted(nd),'imports':len(ni),'exports':len(oldex),'signer':info(ko,'signer')},'firmware_sha256':FW_SHA,'retained_dependencies':mods,'dependency_order':order,'config_delta':{KEY:['n','m']},'resume_source_changes':{n:sha(v) for n,v in edits.items()},'rf_compatibility':'NOT_TESTED','firmware_install':'NOT_AUTHORIZED','activation':'Requires reviewed target state, independent recovery, actual firmware path/identity and explicit approval; no automatic radio activation'}
            package(dest,{'scsc_bt.ko':newraw,'wlbt-firmware-host-only.tar.gz':fw,'candidate.config':read(out/'.config')},meta);note('BT_BLUEZ_HOST_BUILD_ABI_PASS '+json.dumps(meta['new_module'],sort_keys=True));note('WLBT_BLUEZ_CANDIDATE_READY_NOT_FOR_INSTALL '+str(dest)+' SHA256='+b.digest(dest));note('HOST_ONLY_COMPLETE; no board I/O or firmware loading');rc=0
        except Exception as e:
            if 'lf' in locals() and lf.is_file():
                raw=read(lf,8*1024*1024);files['current-build.log']=raw;note('BUILD_LOG_TAIL\n'+raw[-12000:].decode(errors='replace'))
            note('STOP: '+str(e));rc=1
        note('RESULT '+str(result)+'.zip')
    write_evidence(Path(str(result)+'.zip'),files,read(logpath,2*1024*1024),rc)
    return rc
if __name__=='__main__':sys.exit(main())

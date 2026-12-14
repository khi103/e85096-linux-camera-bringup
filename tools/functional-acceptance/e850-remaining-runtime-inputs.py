#!/usr/bin/env python3
"""Private, host-only decision inputs for USB-host and DVS runtime acceptance.
No target I/O, checkout, source change, driver load, or build.
"""
import hashlib, io, json, os, re, subprocess, sys, tempfile, time, zipfile
from pathlib import Path

PUBLIC = Path('/mnt/c/Users/Public')
KERNEL = Path.home()/'soc-project/linux510-out-base/r3-regdb-6eyv3jp4/vendor-src'
REFERENCE = Path.home()/'soc-project/e85096-dvs-bringup'
KPIN = '3b6b9ca5103485746684be1921bc01c0c04c8420'
RPIN = 'ff875bb8fa31bfece6f6b1e937374761fea31170'
POWER = 'e850-autonomous-hdmi-power-20261214-125343-ffe3c2.zip'
PSHA = '5da2cc1cb3be30bf05478a8e6e0b28a146fd4b88ff4e4553497a24acb4eaa74d'
RELEASE = 'e850-release-inputs-20261212-174617-qnmawk55.zip'
RSHA = '64e9d42c05d612e4b7919615b500646d17bd30deabc92557a896c147e5ec79b4'
PATCH_SHA = '60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'
CAP = 12*1024*1024
GIT_ENV = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', LC_ALL='C')

def need(ok, msg):
    if not ok: raise RuntimeError(msg)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def git(repo, *args):
    cp = subprocess.run(['git','-C',str(repo),*args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=GIT_ENV, timeout=90)
    need(cp.returncode == 0, 'git '+args[0]+': '+cp.stderr.decode(errors='replace')[:600])
    need(len(cp.stdout)<=CAP, 'Git output exceeds bound')
    return cp.stdout

def checked_archive(path, digest):
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=CAP, 'Missing/unsafe input '+path.name)
    raw=path.read_bytes(); need(sha(raw)==digest, 'Input hash differs '+path.name)
    z=zipfile.ZipFile(io.BytesIO(raw)); names=z.namelist()
    need(len(names)==len(set(names)) and sum(i.file_size for i in z.infolist())<=48*1024*1024 and z.testzip() is None, 'ZIP integrity/size '+path.name)
    return z

def selected_kernel(n):
    if not re.fullmatch(r'[A-Za-z0-9_./+\-]+',n) or '..' in n.split('/'): return False
    b=n.rsplit('/',1)[-1]
    if n.startswith('drivers/usb/dwc3/'):
        return b in {'Kconfig','Makefile','core.c','core.h','drd.c','host.c','gadget.c','gadget.h','io.h','debug.h','debugfs.c','trace.h'} or ('exynos' in b and b.endswith(('.c','.h')))
    if n.startswith('drivers/usb/host/'):
        return b in {'Kconfig','Makefile','xhci-plat.c','xhci-plat.h','xhci.h'} or ('exynos' in b and b.endswith(('.c','.h')))
    if n.startswith('drivers/usb/notify/') or n.startswith('drivers/usb/typec/') and ('exynos' in b or 'samsung' in b):
        return b.endswith(('.c','.h')) or b in {'Kconfig','Makefile'}
    if n.startswith('drivers/phy/samsung/'):
        return 'usb' in b and b.endswith(('.c','.h')) or b in {'Kconfig','Makefile'}
    if n.startswith('include/linux/usb/') or n.startswith('include/linux/phy/') or n.startswith('include/linux/usb_notify'):
        return ('exynos' in b or 'notify' in b or b in {'role.h','otg.h'}) and b.endswith('.h')
    return False

def selected_reference(n):
    if not re.fullmatch(r'[A-Za-z0-9_./+\-]+',n) or '..' in n.split('/'): return False
    if n in {'docs/E85096-LINUX510-BOOT.md','tools/host/dvsdecode.py','tools/linux510/e850-wifi.sh','tools/linux510/e850-wifi.service'}:return True
    return n.startswith(('tools/linux510/','docs/')) and bool(re.search(r'(?i)(usb[-_ ]?host|ethernet|otg|usb[-_ ]?role|dvs[-_ ]?cap)',n.rsplit('/',1)[-1])) and n.endswith(('.sh','.py','.md','.dts','.dtsi','.patch'))

def tree(repo,pin,*paths):
    raw=git(repo,'ls-tree','-r','--name-only','-z',pin,'--',*paths)
    return [s.decode('utf-8','strict') for s in raw.split(b'\0') if s]

def collect_kernel(repo,pin,patch_sha,config_sha,put):
    need(repo.is_dir() and repo.resolve()==repo and Path(git(repo,'rev-parse','--show-toplevel').decode().strip())==repo,'Kernel source root differs')
    need(git(repo,'rev-parse','HEAD').decode().strip()==pin,'Kernel build worktree HEAD differs')
    # Match the same full tracked patch serialization used in prior release capture.
    patch=git(repo,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')
    need(sha(patch)==patch_sha,'Kernel tracked patch differs from preserved release')
    cfg=repo.parent/'build/.config';need(cfg.is_file() and not cfg.is_symlink() and sha(cfg.read_bytes())==config_sha,'Kernel build config differs')
    names=sorted(n for n in tree(repo,pin,'drivers/usb','drivers/phy/samsung','include/linux/usb','include/linux/phy','include/linux/usb_notify.h') if selected_kernel(n));need(0<len(names)<=120,'USB source inventory bound')
    need({'drivers/usb/dwc3/core.c','drivers/usb/dwc3/host.c'}.issubset(names) and any('exynos' in n for n in names if n.startswith('drivers/usb/dwc3/')),'Actual Exynos USB source closure absent')
    changed=git(repo,'diff','--name-only','--no-renames','-z','HEAD').split(b'\0');need(not any(selected_kernel(n.decode()) for n in changed if n),'USB source differs from pinned build base')
    extras=git(repo,'ls-files','--others','--exclude-standard','-z').split(b'\0');need(not any(selected_kernel(n.decode()) for n in extras if n),'Unreviewed USB source exists')
    for n in names: put('kernel/'+n,git(repo,'show',pin+':'+n))
    return {'status':'SOURCE_CAPTURED','files':len(names),'kernel_pin':pin,'patch_sha256':patch_sha,'config_sha256':config_sha}

def collect_reference(repo,pin,put):
    names=sorted(n for n in tree(repo,pin,'docs','tools/host','tools/linux510') if selected_reference(n));need(0<len(names)<=40,'Reference inventory bound')
    need({'docs/E85096-LINUX510-BOOT.md','tools/host/dvsdecode.py'}.issubset(names),'Reference guide or DVS decoder absent')
    for n in names: put('reference/'+n,git(repo,'show',pin+':'+n))
    return {'status':'SOURCE_CAPTURED','files':len(names),'reference_pin':pin}

def main():
    need(sys.argv[1:]==[] and os.geteuid()!=0,'Run once as ordinary WSL user, no arguments')
    folder=Path(tempfile.mkdtemp(prefix='e850-remaining-runtime-inputs-',dir=PUBLIC)); out=folder.with_suffix('.zip')
    files={}; sections={}; total=0
    def put(name,data):
        nonlocal total
        need(name not in files and len(data)<=2*1024*1024 and total+len(data)<=CAP,'Evidence size/duplicate '+name)
        need(b'\0' not in data and not re.search(rb'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----',data),'Non-text or private-key source '+name)
        files[name]=data;total+=len(data)
    try:
        with checked_archive(PUBLIC/POWER,PSHA) as p:
            a=json.loads(p.read('acceptance.json'));need(a['saved_profile_boot']=='PASS' and a['autonomous_core_and_bridge']=='PASS' and a['physical_hdmi']=='PASS','Prior POWER result not accepted')
        with checked_archive(PUBLIC/RELEASE,RSHA) as z:
            m=json.loads(z.read('manifest.json'))['files']; cfgsha=m['kernel-base/build/.config'][1]
            need(sha(z.read('kernel-base/build/.config'))==cfgsha and sha(z.read('kernel-base/source.patch'))==PATCH_SHA,'Archived provenance mismatch')
            need(z.read('rootfs/reference-commit.txt').decode().strip()==RPIN,'Reference pin differs')
        for label,work in [('usb_host',lambda:collect_kernel(KERNEL,KPIN,PATCH_SHA,cfgsha,put)),('reference_usb_dvs',lambda:collect_reference(REFERENCE,RPIN,put))]:
            try: sections[label]=work()
            except Exception as ex: sections[label]={'status':'BLOCKED','error':str(ex)}
    except Exception as ex:sections['prerequisite']={'status':'BLOCKED','error':str(ex)}
    summary={'scope':'PRIVATE_HOST_SOURCE_ONLY; no target I/O or activation','sections':sections,'files':{n:[len(v),sha(v)] for n,v in files.items()}}
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for n,v in sorted(files.items()):z.writestr(n,v)
        z.writestr('manifest.json',json.dumps(summary,indent=2,sort_keys=True)+'\n')
    with zipfile.ZipFile(out) as z:need(z.testzip() is None and all(sha(z.read(n))==sha(v) for n,v in files.items()),'Archive readback mismatch')
    print(json.dumps(sections,indent=2));print('UPLOAD:',out)
    return 0 if len(sections)==2 and all(v['status']=='SOURCE_CAPTURED' for v in sections.values()) else 1

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e:print('STOP:',e);sys.exit(1)

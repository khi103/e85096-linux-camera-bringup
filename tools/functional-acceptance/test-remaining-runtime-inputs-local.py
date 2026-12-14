#!/usr/bin/env python3
"""Local synthetic Git/real prior-archive regression fixture (not WSL/board)."""
import importlib.util, json, os, subprocess, tempfile, zipfile
from pathlib import Path
P=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('remaining', P/'e850-remaining-runtime-inputs.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)

def reject(f):
    try:f()
    except RuntimeError:return
    raise AssertionError('negative accepted')

with m.checked_archive(P/m.POWER,m.PSHA) as z:
    a=json.loads(z.read('acceptance.json')); assert a['saved_profile_boot']==a['physical_hdmi']==a['autonomous_core_and_bridge']=='PASS'
with m.checked_archive(P/'uart-hdmi-inputs'/m.RELEASE,m.RSHA) as z:
    assert m.sha(z.read('kernel-base/source.patch'))==m.PATCH_SHA
    assert m.sha(z.read('kernel-base/build/.config'))==json.loads(z.read('manifest.json'))['files']['kernel-base/build/.config'][1]
    assert z.read('rootfs/reference-commit.txt').decode().strip()==m.RPIN
assert m.selected_kernel('drivers/usb/dwc3/dwc3-exynos.c') and m.selected_kernel('drivers/usb/host/xhci-exynos.c')
assert not m.selected_kernel('drivers/usb/dwc3/../../unsafe.c') and not m.selected_kernel('drivers/usb/dwc3/dwc3-qcom.c')
assert m.selected_reference('docs/E85096-LINUX510-BOOT.md') and m.selected_reference('tools/host/dvsdecode.py')
with tempfile.TemporaryDirectory() as t:
    root=Path(t); repo=root/'vendor-src';repo.mkdir()
    def git(*a):return subprocess.check_output(['git','-C',str(repo),*a],stderr=subprocess.STDOUT)
    git('init','-q');git('config','user.name','fixture');git('config','user.email','fixture@example.invalid')
    for n in ('drivers/usb/dwc3/core.c','drivers/usb/dwc3/host.c','drivers/usb/dwc3/dwc3-exynos.c','drivers/usb/host/xhci-exynos.c','docs/E85096-LINUX510-BOOT.md','tools/host/dvsdecode.py'):
        p=repo/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(n+'\n')
    git('add','.');git('commit','-qm','fixture');pin=git('rev-parse','HEAD').decode().strip()
    cfg=root/'build/.config';cfg.parent.mkdir();cfg.write_text('CONFIG_USB_DWC3=y\n')
    c=m.sha(cfg.read_bytes());d=m.sha(b'');files={}
    r=m.collect_kernel(repo,pin,d,c,files.__setitem__);assert r['files']==4
    q=m.collect_reference(repo,pin,files.__setitem__);assert q['files']==2
    assert files['kernel/drivers/usb/dwc3/core.c']==b'drivers/usb/dwc3/core.c\n'
    reject(lambda:m.collect_kernel(repo,'0'*40,d,c,files.__setitem__))
    reject(lambda:m.collect_kernel(repo,pin,d,'0'*64,files.__setitem__))
    p=repo/'drivers/usb/dwc3/core.c';p.write_text('modified\n');reject(lambda:m.collect_kernel(repo,pin,d,c,files.__setitem__))
    git('restore','drivers/usb/dwc3/core.c');extra=repo/'drivers/usb/dwc3/exynos-unreviewed.c';extra.write_text('extra\n');reject(lambda:m.collect_kernel(repo,pin,d,c,files.__setitem__))
    reject(lambda:m.collect_reference(repo,'0'*40,files.__setitem__))
    f=root/'bad.zip';f.write_bytes(b'bad');reject(lambda:m.checked_archive(f,'0'*64))
    print('LOCAL prior POWER/release identities, pinned Git source selection and 6 rejection cases PASS; actual WSL NOT_RUN')

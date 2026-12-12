#!/usr/bin/env python3
"""Replay real recovery and STEP48 evidence; synthetic package/source/ABI guards."""
import hashlib, importlib.util, io, json, pathlib, subprocess, tarfile, tempfile
p=pathlib.Path(__file__).with_name('e850-prepare-wlbt-bluez.py')
s=importlib.util.spec_from_file_location('m',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
root=p.parent
raw=(root/m.LOG).read_bytes();m.prior(raw)
e=root/m.EVID
if not e.exists():e=root/'residual-inputs'/m.EVID
cfg,sym,g=m.evidence(e.read_bytes());rows,old,filtered=m.split_exports(sym)
assert len(old)==4 and len(g['modules'])==144 and not any(m.own(v[1]) for v in m.symbols(filtered).values())
assert len(rows)==len(m.symbols(filtered))+4
expected=cfg.replace(b'# CONFIG_SCSC_BT_BLUEZ is not set',b'CONFIG_SCSC_BT_BLUEZ=y');m.config_delta(cfg,expected)
assert m.closure(g,['scsc_wlan'])==g['closures']['wifi']['order']
order=m.closure(g,['scsc_wlan','scsc_bt']);assert order[-1]=='scsc_bt' and len(order)==len(set(order))
for n in order:
    assert all(k in g['builtin'] or order.index(k)<order.index(n) for k in g['modules'][n]['depends'])
rejects=0
def reject(fn):
    global rejects
    try:fn()
    except RuntimeError:rejects+=1;return
    raise AssertionError('Expected rejection')
reject(lambda:m.prior(raw+b'x'))
reject(lambda:m.config_delta(cfg,cfg))
reject(lambda:m.config_delta(cfg,expected.replace(b'CONFIG_BT=y',b'CONFIG_BT=m')))
reject(lambda:m.config_delta(cfg,expected+b'\nCONFIG_FAKE=y\n'))
reject(lambda:m.config_delta(cfg,expected+b'\nCONFIG_BT=y\n'))
m.scope([m.BT+'/Kconfig',m.BT+'/bluez.c','arch/arm64/configs/vendor_defconfig'])
reject(lambda:m.scope([m.BT+'/Kconfig']))
reject(lambda:m.scope([m.BT+'/bluez.c','drivers/misc/samsung/scsc/mx.c']))
reject(lambda:m.scope([m.BT+'/../bluez.c']))
ex=b''.join(l for l in sym.splitlines(keepends=True) if m.own(l.split()[2].decode()));m.check_exports(ex,old)
reject(lambda:m.check_exports(ex.replace(b'0x1db70e31',b'0x00000000'),old))
reject(lambda:m.check_exports(ex.splitlines(keepends=True)[0],old))
sel=sorted(m.HCI|{'module_layout'});imp=b''.join(('0x%08x %s\n'%(rows[n][0],n)).encode() for n in sel)
a,deps=m.imports(imp,rows,True);assert not deps and set(a)==set(sel)
reject(lambda:m.imports(b''.join(l for l in imp.splitlines(keepends=True) if b'hci_register_dev' not in l),rows,True))
reject(lambda:m.imports(imp+b'0x00000001 nonexistent\n',rows,True))
reject(lambda:m.imports(imp+imp,rows,True))
reject(lambda:m.imports(b'0x00000000 module_layout\n',rows,False))
reject(lambda:m.closure(g,['missing']))
reject(lambda:m.closure(g,['scsc_bt'],{'scsc_bt':['scsc_bt']}))
# Mock actual package format; bytes are deliberately synthetic, not firmware.
files={'vendor/etc/wifi/mx140.bin':b'S612_E3830_C4_Y19W51A'+b'\0'*1024,'vendor/etc/wifi/slsi_reg_database.bin':b'x'}
files.update({'vendor/etc/wifi/mx140/conf/test%d.hcf'%i:b'x' for i in range(6)})
meta={'kind':'HOST_ONLY_NOT_FOR_INSTALL','runtime':'NOT_RUN','vendor_sha256':m.VENDOR_SHA,'lp_metadata_sha256':m.LP_SHA,'firmware_names':['mx140.bin'],'hcf_count':6,'regdb_present':True}
with tempfile.TemporaryDirectory() as tmp:
    d=pathlib.Path(tmp);out=d/'fixture.tar.gz';m.package(out,files,meta);b=out.read_bytes();mf=m.firmware(b,m.sha(b));assert mf['hcf_count']==6
    reject(lambda:m.firmware(b,m.FW_SHA))
    bad=d/'bad.tar.gz';m.package(bad,{**files,'vendor/etc/wifi/../bad':b'x'},meta);reject(lambda:m.firmware(bad.read_bytes(),m.sha(bad.read_bytes())))
    bad=d/'bad-count.tar.gz';m.package(bad,files,dict(meta,hcf_count=7));reject(lambda:m.firmware(bad.read_bytes(),m.sha(bad.read_bytes())))
    try:m.package(out,files,meta)
    except FileExistsError:pass
    else:raise AssertionError('overwrite accepted')
    # Real git grep source scope fixture, using exact retained helper API.
    bt=d/m.BT;bt.mkdir(parents=True);(bt/'Kconfig').write_text('config SCSC_BT_BLUEZ\n bool "BlueZ"\n');(bt/'bluez.c').write_text('#ifdef CONFIG_SCSC_BT_BLUEZ\nvoid f(void) { hci_register_dev(0); hci_recv_frame(0,0); }\n#endif\n')
    subprocess.run(['git','init','-q',str(d)],check=True);subprocess.run(['git','-C',str(d),'add',m.BT],check=True)
    h=m.helper(root/m.HELPER);paths=m.source_contract(h,d,lambda _:None);assert len(paths[0])==2 and len(paths[1])==1
    other=d/'shared.c';other.write_text('#ifdef CONFIG_SCSC_BT_BLUEZ\n#endif\n');subprocess.run(['git','-C',str(d),'add','shared.c'],check=True);reject(lambda:m.source_contract(h,d,lambda _:None))
compile(p.read_text(),str(p),'exec')
print('LOCAL_PASS: real recovery log/config/15329-symbol ABI and graph replay; %d negative cases, real synthetic git scope, HCI import and tar fixtures; no actual WSL build or firmware read'%rejects)

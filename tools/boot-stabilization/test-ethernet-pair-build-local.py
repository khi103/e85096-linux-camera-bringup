#!/usr/bin/env python3
"""Replay actual config/STOP; synthetic Kconfig and ABI fixtures, no kernel build."""
import ast, hashlib, importlib.util, io, pathlib, tempfile, zipfile
here=pathlib.Path(__file__).parent
p=here/'e850-ethernet-pair-build.py'
spec=importlib.util.spec_from_file_location('pair',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
spec=importlib.util.spec_from_file_location('old',here/'e850-ethernet-build.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
m.prior(here/m.PRIOR);m.failure(here/m.FAIL_LOG)
with zipfile.ZipFile(here/m.PRIOR) as z,zipfile.ZipFile(io.BytesIO(z.read('source-closure.zip'))) as zz:
    raw=zz.read('config.txt')
assert hashlib.sha256(raw).hexdigest()==m.HASHES['.config'];cfg=m.config(raw);m.validate_config(cfg)
assert cfg['CONFIG_SMSC_PHY']==cfg['CONFIG_USB_NET_SMSC95XX']=='n'
assert all(cfg['CONFIG_'+x]=='y' for x in ('CRC16','CRC32','BITREVERSE','PHYLIB','MDIO_BUS','USB_USBNET'))
new=m.candidate_config(raw);m.check_candidate(raw,new)
assert {k for k,v in m.config(new).items() if cfg.get(k)!=v}=={'CONFIG_SMSC_PHY','CONFIG_USB_NET_SMSC95XX'}
negative=0
def reject(fn,part=None):
    global negative
    try:fn()
    except RuntimeError as e:
        if part:assert part in str(e),str(e)
        negative+=1;return
    raise AssertionError('Expected rejection')
for key in ('CRC16','PHYLIB','SMSC_PHY','USB_NET_SMSC95XX'):
    c=dict(cfg);c['CONFIG_'+key]='m';reject(lambda:m.validate_config(c))
reject(lambda:m.check_candidate(raw,new.replace(b'CONFIG_PHYLIB=y',b'CONFIG_PHYLIB=m')),'unexpected changes')
reject(lambda:m.check_candidate(raw,new.replace(b'CONFIG_SMSC_PHY=m',b'# CONFIG_SMSC_PHY is not set')),'unexpected changes')
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp);usb=root/m.DRIVER;phy=root/m.PHY;usb.mkdir(parents=True);phy.mkdir(parents=True)
    # Actual failure establishes SMSC_PHY select; full vendor Kconfig unavailable locally.
    k='config USB_NET_SMSC95XX\n\ttristate "SMSC"\n\tdepends on USB_USBNET\n\tselect CRC32\n\tselect CRC16\n\tselect BITREVERSE\n\tselect SMSC_PHY\n\thelp\n\t  Fixture only.\n'
    pk='config SMSC_PHY\n\ttristate "SMSC PHY"\n\thelp\n\t  Fixture only.\n'
    (usb/'Kconfig').write_text(k);(phy/'Kconfig').write_text(pk)
    (usb/'Makefile').write_text('obj-$(CONFIG_USB_NET_SMSC95XX) += smsc95xx.o\n');(phy/'Makefile').write_text('obj-$(CONFIG_SMSC_PHY) += smsc.o\n')
    for n in m.SOURCES:(root/n).write_text('fixture')
    m.git=old.git=lambda tree,*args,**kw:(args[-1]+'\n').encode()
    reject(lambda:old.source_contract(root,cfg),'Selected dependency not built in: SMSC_PHY')
    assert m.source_contract(root,cfg)==m.SOURCES
    (usb/'Kconfig').write_text(k.replace('select SMSC_PHY','select SMSC_PHY\n\tselect UNREVIEWED'));reject(lambda:m.source_contract(root,cfg),'Unreviewed selected dependency')
    (usb/'Kconfig').write_text(k);(phy/'Kconfig').write_text(pk.replace('\thelp','\tselect UNKNOWN_PHY_DEP\n\thelp'));reject(lambda:m.source_contract(root,cfg),'Unreviewed selected dependency')
    (phy/'Kconfig').write_text(pk);(phy/'smsc.c').unlink();reject(lambda:m.source_contract(root,cfg),'Missing tracked driver source')
    (phy/'smsc.c').write_text('fixture');(phy/'Makefile').write_text('obj-y += smsc.o\n');reject(lambda:m.source_contract(root,cfg),'Kbuild rule changed')
    q=root/'bad.log';q.write_bytes((here/m.FAIL_LOG).read_bytes()+b'x');reject(lambda:m.failure(q),'identity mismatch')
base=b'0x00000001 module_layout vmlinux EXPORT_SYMBOL\n0x00000002 usbnet_probe vmlinux EXPORT_SYMBOL\n0x00000003 phy_read vmlinux EXPORT_SYMBOL\n0x00000004 unknown other_mod EXPORT_SYMBOL\n'
extra=b'0x00000005 smsc_helper /fixture/smsc EXPORT_SYMBOL_GPL\n'
phy=b'0x00000001 module_layout\n0x00000003 phy_read\n'
mac=b'0x00000001 module_layout\n0x00000002 usbnet_probe\n'
assert m.imports(phy,base,extra,'smsc','')==2
assert m.imports(mac,base,extra,'smsc95xx','')==2
assert m.imports(mac+b'0x00000005 smsc_helper\n',base,extra,'smsc95xx','smsc')==3
reject(lambda:m.imports(mac.replace(b'00000002',b'00000003'),base,extra,'smsc95xx',''),'CRC mismatch')
reject(lambda:m.imports(mac+b'0x00000004 unknown\n',base,extra,'smsc95xx','other_mod'),'Unexpected retained module dependency')
reject(lambda:m.imports(mac+b'0x00000005 smsc_helper\n',base,extra,'smsc95xx',''),'dependency metadata')
reject(lambda:m.imports(phy,base,extra+b'0x00000001 module_layout /fixture/smsc EXPORT_SYMBOL\n','smsc',''),'collide')
reject(lambda:m.imports(phy+b'0x00000005 smsc_helper\n',base,extra,'smsc','smsc'),'Self import')
reject(lambda:m.imports(mac,base,b'0x00000005 smsc_helper /fixture/unexpected EXPORT_SYMBOL\n','smsc95xx',''),'Unexpected external export owner')
# Actual entrypoint uses new helpers before any build, both drivers in one Kbuild,
# checks config after olddefconfig/prepare/build, checks ABI before final PASS.
tree=ast.parse(p.read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main');source=ast.get_source_segment(p.read_text(),main)
assert source.index('failure(P/FAIL_LOG)')<source.index('source_contract(S,cfg)')<source.index('work=Path(')<source.index("build(cmd+['olddefconfig']")
assert "obj-m := smsc.o smsc95xx.o\\n" in source and "for name in ('smsc','smsc95xx'):" in source
assert source.count('check_candidate(original_config,')==3 and source.index('n=imports(')<source.index('SMSC_PHY_AND_SMSC95XX_HOST_BUILD_ABI_PASS')
compile(p.read_text(),str(p),'exec')
print(f'LOCAL_PASS: actual archive/config/STOP replay; {negative} negative cases including old guard; 3 import positive cases; entrypoint AST; no WSL build')

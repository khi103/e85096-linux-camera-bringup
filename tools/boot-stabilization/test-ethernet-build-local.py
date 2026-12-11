#!/usr/bin/env python3
"""Local replay of actual maintenance ZIP/config and synthetic negative fixtures."""
import hashlib, importlib.util, io, pathlib, tempfile, zipfile
p=pathlib.Path(__file__).with_name('e850-ethernet-build.py')
s=importlib.util.spec_from_file_location('m',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
a=p.with_name(m.PRIOR);m.prior(a)
with zipfile.ZipFile(a) as z, zipfile.ZipFile(io.BytesIO(z.read('source-closure.zip'))) as zz:
    cfg=zz.read('config.txt')
    assert 'drivers/usb/net/smsc95xx.c' in zz.read('manifest.json').decode()
assert hashlib.sha256(cfg).hexdigest()==m.HASHES['.config'];m.validate_config(m.config(cfg))
def reject(fn):
    try:fn()
    except RuntimeError:return
    raise AssertionError('Expected rejection')
for x in ('USB_USBNET','PHYLIB','USB_NET_SMSC95XX'):
    c=m.config(cfg);c['CONFIG_'+x]='m';reject(lambda:m.validate_config(c))
base=b'0x00000001\tmodule_layout\tvmlinux\tEXPORT_SYMBOL\n0x00000002\tusbnet_probe\tvmlinux\tEXPORT_SYMBOL\n'
assert m.imports(b'0x00000001 module_layout\n0x00000002 usbnet_probe\n',base)==2
for bad in (b'0x00000003 module_layout\n0x00000002 usbnet_probe\n',b'0x00000001 module_layout\n0x00000002 unknown\n',b'0x00000001 module_layout\n0x00000001 module_layout\n',b'0x00000002 usbnet_probe\n'):
    reject(lambda:m.imports(bad,base))
with tempfile.TemporaryDirectory() as t:
    q=pathlib.Path(t)/'bad.zip';q.write_bytes(a.read_bytes()+b'x');reject(lambda:m.prior(q))
    root=pathlib.Path(t);d=root/m.DRIVER;d.mkdir(parents=True)
    (d/'Kconfig').write_text('config USB_NET_SMSC95XX\n\ttristate "SMSC"\n\tdepends on USB_USBNET\n\tselect CRC32\n')
    (d/'Makefile').write_text('obj-$(CONFIG_USB_NET_SMSC95XX) += smsc95xx.o\n')
    for n in ('smsc95xx.c','smsc95xx.h'):(d/n).write_text('fixture')
    original=m.git;m.git=lambda tree,*args,**kw:(args[-1]+'\n').encode()
    try:
        assert m.source_contract(root,m.config(cfg))==['smsc95xx.c','smsc95xx.h']
        (d/'smsc95xx.h').unlink();reject(lambda:m.source_contract(root,m.config(cfg)))
        (d/'smsc95xx.h').write_text('fixture');(d/'Makefile').write_text('obj-y += smsc95xx.o\n');reject(lambda:m.source_contract(root,m.config(cfg)))
    finally:m.git=original
compile(p.read_text(),str(p),'exec')
print('LOCAL_PASS: actual archive/config, 10 negatives (archive/config/CRC/source), synthetic source-contract and CRC positives; no WSL build')

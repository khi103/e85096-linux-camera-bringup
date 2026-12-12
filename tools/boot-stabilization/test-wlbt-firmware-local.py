#!/usr/bin/env python3
"""Actual archived driver/step log replay plus synthetic GPT/LP/firmware fixtures.
No original disk or e2fsprogs/WSL/target execution in this fixture.
"""
import importlib.util, io, hashlib, struct, tempfile, json
from pathlib import Path
p=Path(__file__).with_name('e850-prepare-wlbt-firmware.py');s=importlib.util.spec_from_file_location('m',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
# Allow locally materialized exact archived config in a separate folder.
import sys
assert m.sha(p.with_name(m.LOG).read_bytes())==m.LOG_SHA
m.P=Path(sys.argv[1]) if len(sys.argv)>1 else p.parent
assert 'CONFIG_SCSC_BT_BLUEZ not set' in m.driver_context()['bt']
neg=0
def reject(fn):
    global neg
    try:fn()
    except (RuntimeError,ValueError,OSError):neg+=1;return
    raise AssertionError('Expected rejection')
def fixsha(b,off):
    b=bytearray(b);b[off:off+32]=b'\0'*32;b[off:off+32]=hashlib.sha256(b).digest();return bytes(b)
def n36(n):return n.encode().ljust(36,b'\0')
# Synthetic small non-A/B image: 512 sectors, vendor occupies 32 sectors at super+64 sectors.
sectors=512;extent=(16,399);limit=240*512;base=extent[0]*512;span=(extent[1]-extent[0]+1)*512
arr=bytearray(24*128);off=11*128;arr[off:off+16]=b'1'*16;arr[off+16:off+32]=b'2'*16;struct.pack_into('<QQ',arr,off+32,*extent);arr[off+56:off+128]='super'.encode('utf-16le').ljust(72,b'\0');ah=m.sha(arr)
gpt=bytearray(512);struct.pack_into('<8sIIIIQQQQ16sQIII',gpt,0,b'EFI PART',0x10000,92,0,0,1,sectors-1,8,sectors-2,b'3'*16,2,24,128,m.crc(arr));struct.pack_into('<I',gpt,16,m.crc(gpt[:92]))
geom=fixsha(struct.pack('<II32sIII',0x616c4467,52,b'\0'*32,4096,1,4096),8)
parts=n36('vendor')+struct.pack('<IIII',1,0,1,0);ext=struct.pack('<QIQI',32,0,64,0);group=n36('default')+struct.pack('<IQ',0,0);dev=struct.pack('<QIIQ',48,4096,0,span)+n36('super')+struct.pack('<I',0)
t=parts+ext+group+dev;hdr=bytearray(128);struct.pack_into('<IHHI',hdr,0,0x414c5030,10,0,128);struct.pack_into('<I',hdr,44,len(t));hdr[48:80]=hashlib.sha256(t).digest();pos=0
for i,b in enumerate((parts,ext,group,dev)):struct.pack_into('<III',hdr,80+12*i,pos,1,len(b));pos+=len(b)
meta=fixsha(hdr,12)+t
raw=bytearray(limit);raw[512:1024]=gpt;raw[1024:1024+len(arr)]=arr;raw[base+4096:base+4096+52]=geom;raw[base+8192:base+8192+52]=geom
for o in (base+12288,base+16384):raw[o:o+len(meta)]=meta
payload=b'V'*(32*512);start=base+64*512;raw[start:start+len(payload)]=payload
assert m.gpt(io.BytesIO(raw),limit,ah,extent,sectors)==(base,span)
ranges,h=m.vendor_ranges(io.BytesIO(raw),base,span,limit);assert ranges==[(start,len(payload))]
assert h==m.sha(meta)
with tempfile.TemporaryDirectory() as td:
    d=Path(td);assert m.copy_vendor(io.BytesIO(raw),ranges,limit,d/'vendor.img')==(len(payload),m.sha(payload));reject(lambda:m.copy_vendor(io.BytesIO(raw),ranges,limit,d/'vendor.img'))
    w=d/'wifi';(w/'mx140/conf/wlan').mkdir(parents=True);(w/'mx140.bin').write_bytes(b'F'*131072);(w/'mx140/conf/wlan/wlan.hcf').write_bytes(b'config');(w/'slsi_reg_database.bin').write_bytes(b'regdb');(w/'unrelated.txt').write_text('not exported')
    files,bins,hcf=m.firmware_files(w);assert set(files)=={'mx140.bin','mx140/conf/wlan/wlan.hcf','slsi_reg_database.bin'}
    mf=m.package(d/'candidate.tar.gz',files,{'kind':'HOST_ONLY_NOT_FOR_INSTALL'});assert len(mf['files'])==3;reject(lambda:m.package(d/'candidate.tar.gz',files,{}))
    (w/'mx140/conf/wlan/wlan.hcf').unlink();reject(lambda:m.firmware_files(w));(w/'mx140/conf/wlan/wlan.hcf').write_bytes(b'config');(w/'mx140.bin').rename(w/'mx140_s611.bin');reject(lambda:m.firmware_files(w));(w/'mx140_s611.bin').rename(w/'mx140.bin');(w/'redirect').symlink_to(d);reject(lambda:m.firmware_files(w))
for loc in (512+16,1024+10,base+4096+8,base+8192+8,base+12288+12,base+16384+48,base+12288+128):
    bad=bytearray(raw);bad[loc]^=1
    if loc<base:reject(lambda:m.gpt(io.BytesIO(bad),limit,ah,extent,sectors))
    else:reject(lambda:m.vendor_ranges(io.BytesIO(bad),base,span,limit))
reject(lambda:m.gpt(io.BytesIO(raw),limit,'0'*64,extent,sectors));reject(lambda:m.gpt(io.BytesIO(raw),limit,ah,(17,399),sectors));reject(lambda:m.vendor_ranges(io.BytesIO(raw),base,span,start+len(payload)-1));reject(lambda:m.read_at(io.BytesIO(b'x'),0,2,2))
compile(p.read_text(),str(p),'exec');print('LOCAL_PASS: actual archived config and success log, synthetic GPT/LP primary+backup, copy and firmware archive; rejected',neg,'negative cases; actual backup/e2fsprogs/WSL NOT RUN')

import importlib.util, json, pathlib, re, struct, zipfile, zlib, ast
P=pathlib.Path('/mnt/data')
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load(P/'e850-promote-platform-default.py');base=load(P/'e850-platform-acceptance.py');res=load(P/'e850-inputs/e850-resume-camera-uboot.py');prep=load(P/'e850-prepare-autonomous-platform.py');z=zipfile.ZipFile(P/m.PRIOR);s=z.read('uart.log').decode(errors='replace');saved={}
keys=('bootdev','bootdevnum','bootdevpart','bootdelay','fdt_high','initrd_high','e850_kernel','e850_dtb','e850_initrd','e850_fdt','bootcmd','bootargs')
for k,v in re.findall(r'(?m)^([A-Za-z_][\w]*)=([^\r\n]+)\r?$',s):
 if k in keys and k not in saved:saved[k]=v
assert set(saved)==set(keys);new=m.candidate(saved,res);assert ' '.join(m.bootcmd_parts(new['bootcmd']))==new['bootcmd'];assert new['bootargs']==res.ARGS
required=tuple(prep.ORDER)+('e850_tmu_init_read',);mf,k=m.actual((P/m.PRIOR).read_bytes(),base,required);assert len(k)==146909
for after in [False,True]:compile(m.guard_source(base,'test',mf,required,after=after),'target','exec')
def slot(v,flag):
 b=b'\0'.join((k+'='+x).encode() for k,x in v.items())+b'\0\0';b=b.ljust(65531,b'\0');return struct.pack('<I',zlib.crc32(b)&0xffffffff)+bytes([flag])+b
assert m.env_check(slot(saved,1)+b'\0'*65536,saved)==[(0,1)]
assert len(m.env_check(slot(saved,1)+slot(new,2),saved,new))==2
for raw in (b'',slot(new,2)+b'\0'*65536,slot(saved,1)+b'\0'*65536):
 try:m.env_check(raw,saved,new)
 except RuntimeError:pass
 else:raise AssertionError('Rejected environment accepted')
for bad in [dict(saved,bootcmd='unexpected'),dict(saved,e850_dtb=new['e850_dtb'])]:
 try:m.candidate(bad,res)
 except RuntimeError:pass
 else:raise AssertionError('Bad environment accepted')
# Check actual UART CPU map and CRC lines; no in-memory map repair required.
for i,v in enumerate((0,1,2,3,0x100,0x101,0x102,0x103)):
 assert re.search(r'fdt print /cpus/cpu@'+f'{i:04d}'+r' reg\r?\nreg = <0x00000000 0x'+f'{v:08x}'+r'>',s)
for addr,name,n,crc in res.BOOT_FILES:assert re.search(r'CRC32 for '+f'{addr:x}'+r' \.\.\. '+f'{addr+n-1:x}'+r' ==> '+crc,s)
assert len(re.findall(r"a\.command\(fd,'saveenv'",(P/'e850-promote-platform-default.py').read_text()))==1
print('ACTUAL_ARCHIVE_AND_ENV_PLAN_PASS; 2 synthetic backup positives, 5 negatives; guard compile and actual CRC/CPU map anchors PASS; real WSL/U-Boot NOT RUN')

#!/usr/bin/env python3
"""Isolated scsc_wlan host candidate. Preserve original DB and firmware policy; no board access."""
import binascii, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
REG='e850-wlan-regulatory-20261214-153117-c8f27e.zip'; REG_SHA='a20965b2077aa2e2c32612f47ee946d8c13695aee9660d95f540b5a9b6bc97fe'
LAST='e850-wlan-regdb-match-20261214-214616-53a0c1.zip'; LAST_SHA='cb5b6e6801cf9d9628184fd9bb881a6ee34b5885dd118339b2451f4c7119a778'
H='e850-resume-wlbt-bluez-transport.py'; H_SHA='49a60810f39f1a02bd4d105045997954388adfe4e928178ef316ac76df010bec'
DIR='drivers/net/wireless/scsc'; DB_SHA='98dbbb5f60eba916be85955c69a0fe9a755e9532184bad78e4b9d566a74b9f58'
SRC={'reg_info.c':'76c6135b03a1d4b819ef10563fddafe1d611de323ef4ca98e7de4eddedda892f','mgt.c':'f624f459bf855a76734401affd710c67e4ec834472eeb71213b4fc10b95348fb','reg_info.h':'439c16e3bd25e3681bc9b56f8ebc2eb538a01f3920ecf57d0664b43ec452e817'}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,cap=8*1024*1024):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p));b=p.read_bytes();need(sha(b)==h,'Identity differs '+str(p));return b
def replace(s,a,b):
    need(s.count(a)==1,'Source anchor differs '+a[:80]);return s.replace(a,b,1)
def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/LAST,LAST_SHA))) as z:
        need(z.testzip() is None,'Match archive CRC');j=json.loads(z.read('summary.json'));need(j['status']=='BLOCKED_NO_VERIFIED_MATCHING_REFERENCE_DB' and not j['candidates'] and j['old_db']['counts']==[55,118,109,252],'Previous decision differs')
    with zipfile.ZipFile(io.BytesIO(checked(root/REG,REG_SHA))) as z:
        need(z.testzip() is None,'Regulatory archive CRC');db=z.read('slsi_reg_database.bin');src={n:z.read('source/'+DIR+'/'+n) for n in SRC}
    need(len(db)==6640 and sha(db)==DB_SHA and binascii.crc32(db)==0xa713b7ac,'Original DB differs')
    need({n:sha(v) for n,v in src.items()}==SRC,'Reviewed source differs');return db,src

# Read-only prevalidator. No rule conversion, new country data, power/flag edits,
# version synthesis, cfg80211 changes, or removal of the firmware fallback.
# CRC is a format discriminator only; the input SHA256 is pinned on the host.
VALIDATOR=r'''
static bool e850_db_u32(const u8 *p, size_t size, size_t *pos, u32 *v)
{
	if (*pos > size || size - *pos < 4)
		return false;
	p += *pos;
	*v = (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24);
	*pos += 4;
	return true;
}

static u32 e850_db_crc(const u8 *p, size_t size)
{
	u32 crc = ~0U;
	int bit;
	while (size--) {
		crc ^= *p++;
		for (bit = 0; bit < 8; bit++)
			crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320U : 0);
	}
	return ~crc;
}

static bool e850_db_layout(const u8 *p, size_t size, bool legacy)
{
	size_t pos = 0;
	u32 version, major, minor, nf, nr, nc, nn, a, b, c, i, j;
	if (!p || size > 2 * 1024 * 1024 ||
	    !e850_db_u32(p, size, &pos, &version))
		return false;
	if (legacy) {
		if (version != 1 || size != 6640 || e850_db_crc(p, size) != 0xa713b7acU)
			return false;
	} else {
		if (!e850_db_u32(p, size, &pos, &major) ||
		    !e850_db_u32(p, size, &pos, &minor) || major == ~0U || minor == ~0U)
			return false;
	}
	if (!e850_db_u32(p, size, &pos, &nf) || !nf || nf > 4096 || nf > (size - pos) / 12)
		return false;
	for (i = 0; i < nf; i++) {
		if (!e850_db_u32(p, size, &pos, &a) || !e850_db_u32(p, size, &pos, &b) ||
		    !e850_db_u32(p, size, &pos, &c) || !a || a >= b || b > 100000 || !c || c > 100000)
			return false;
	}
	if (!e850_db_u32(p, size, &pos, &nr) || !nr || nr > 4096 || nr > (size - pos) / 12)
		return false;
	for (i = 0; i < nr; i++) {
		if (!e850_db_u32(p, size, &pos, &a) || a >= nf ||
		    !e850_db_u32(p, size, &pos, &b) || !e850_db_u32(p, size, &pos, &c))
			return false;
	}
	if (!e850_db_u32(p, size, &pos, &nc) || !nc || nc > 4096 || nc > (size - pos) / 4)
		return false;
	for (i = 0; i < nc; i++) {
		if (!e850_db_u32(p, size, &pos, &a) || !a || a > 12)
			return false;
		for (j = 0; j < a; j++)
			if (!e850_db_u32(p, size, &pos, &b) || b >= nr)
				return false;
	}
	if (!e850_db_u32(p, size, &pos, &nn) || !nn || nn > 1024 || nn > (size - pos) / 8)
		return false;
	for (i = 0; i < nn; i++)
		if (!e850_db_u32(p, size, &pos, &a) || !e850_db_u32(p, size, &pos, &b) || b >= nc)
			return false;
	return pos == size && (!legacy || (nf == 55 && nr == 118 && nc == 109 && nn == 252));
}
'''
def transform(src):
    need({n:sha(v) for n,v in src.items()}==SRC,'Original sources changed')
    s=src['reg_info.c'].decode();m=src['mgt.c'].decode()
    s=replace(s,'int slsi_read_regulatory(struct slsi_dev *sdev)\n',VALIDATOR+'\nint slsi_read_regulatory(struct slsi_dev *sdev)\n')
    s=replace(s,'\tint script_version = 0;\n','\tint script_version = 0;\n\tbool legacy;\n')
    s=replace(s,'\tif (firmware_read(firm, &script_version, sizeof(uint32_t), &offset) < 0) {','\tlegacy = e850_db_layout(firm->data, firm->size, true);\n\tif (!legacy && !e850_db_layout(firm->data, firm->size, false)) {\n\t\tSLSI_ERR(sdev, "Unrecognized or invalid regulatory DB layout\\n");\n\t\tgoto exit;\n\t}\n\tif (firmware_read(firm, &script_version, sizeof(uint32_t), &offset) < 0) {')
    a=s.index('\tif (firmware_read(firm, &sdev->regdb.db_major_version');b=s.index('\tif (firmware_read(firm, &num_freqbands',a)
    s=s[:a]+'\tif (legacy) {\n\t\t/* No DB release version exists in the legacy header. */\n\t\tsdev->regdb.db_major_version = ~0U;\n\t\tsdev->regdb.db_minor_version = ~0U;\n\t} else {\n'+''.join('\t'+l+'\n' for l in s[a:b].splitlines())+'\t}\n'+s[b:]
    a=s.index('\tSLSI_INFO(sdev, "Regulatory Version:');b=s.index('\n\n',a)
    s=s[:a]+'\tif (legacy)\n\t\tSLSI_INFO(sdev, "Legacy regulatory layout; DB release version unavailable\\n");\n\telse\n'+''.join('\t'+l+'\n' for l in s[a:b].splitlines()).rstrip('\n')+s[b:]
    m=replace(m,'\tif (sdev->regdb.regdb_state == SLSI_REG_DB_SET) {\n\t\tsdev->reg_dom_version =','\tif (sdev->regdb.regdb_state == SLSI_REG_DB_SET &&\n\t    sdev->regdb.db_major_version != ~0U && sdev->regdb.db_minor_version != ~0U) {\n\t\tsdev->reg_dom_version =')
    # Do not silently substitute country index zero when a legacy lookup fails.
    a='\tdomain_info->regdomain->alpha2[0] = sdev->regdb.country[country_index].alpha2[0];'
    m=replace(m,a,'\tif (sdev->regdb.db_major_version == ~0U && i == sdev->regdb.num_countries)\n\t\treturn -EINVAL;\n\n'+a)
    return {'reg_info.c':s.encode(),'mgt.c':m.encode(),'reg_info.h':src['reg_info.h']}

def own(owner):return owner==DIR+'/scsc_wlan' or owner=='scsc_wlan' or owner.endswith('/'+DIR+'/scsc_wlan')
def import_map(raw,rows):
    got={}
    for line in raw.decode().splitlines():
        f=line.split();need(len(f)==2 and re.fullmatch(r'0x[0-9a-fA-F]+',f[0]) and f[1] not in got,'Invalid import row');need(f[1] in rows and not own(rows[f[1]][1]) and int(f[0],16)==rows[f[1]][0],'Import CRC mismatch '+f[1]);got[f[1]]=int(f[0],16)
    need('module_layout' in got,'Missing module_layout');return got

def build(root,report):
    db,src=evidence(root);new=transform(src);report['source_sha256']={n:sha(v) for n,v in new.items()}
    p=root/H;h=types.ModuleType('build_helpers');h.__file__=str(p);exec(compile(checked(p,H_SHA),str(p),'exec'),h.__dict__)
    b=h.helper(root/h.HELPER);delta=b.check_baseline();cfg,sym,graph=h.evidence(h.checked(root/h.EVID,h.EVID_SHA,4*1024*1024));need((b.OLD/'.config').read_bytes()==cfg and (b.OLD/'Module.symvers').read_bytes()==sym,'Baseline config/symbols differ')
    need(h.config(cfg).get('CONFIG_SCSC_WLAN')=='m','WLAN not a module')
    for n,v in src.items():need(checked(b.S/DIR/n,SRC[n])==v,'Retained kernel source differs '+n)
    rows=h.symbols(sym);oldexp={k:(v[0],v[2]) for k,v in rows.items() if own(v[1])};filtered=b''.join(l for l in sym.splitlines(keepends=True) if not own(l.split()[2].decode()))
    modinfo=graph['modules']['scsc_wlan'];oldko=b.OLD/'module-root/lib/modules'/h.REL/modinfo['path'];need(len(h.checked(oldko,modinfo['sha256']))==modinfo['bytes'],'Original WLAN module differs')
    for n in h.closure(graph,['scsc_wlan']):
        v=graph['modules'][n];need(len(h.checked(b.OLD/'module-root/lib/modules'/h.REL/v['path'],v['sha256']))==v['bytes'],'Dependency differs '+n)
    env=dict(os.environ,PATH=str(b.LLVM)+':'+os.environ['PATH'])
    for k in tuple(env):
        if k.startswith(('KBUILD_','KCONFIG_')) or k in ('MAKEFLAGS','MFLAGS','MAKEOVERRIDES','LOCALVERSION','KCFLAGS','KCPPFLAGS','KAFLAGS','ARCH','CROSS_COMPILE','LLVM','LLVM_IAS'):env.pop(k,None)
    for k in ('make','git','modinfo','modprobe','aarch64-linux-gnu-gcc','arm-linux-gnueabi-gcc'):need(shutil.which(k,path=env['PATH']),'Missing tool '+k)
    need('r450784e' in b.run(b.LLVM/'clang','--version',env=env).decode() and '14.0.7' in b.run(b.LLVM/'ld.lld','--version',env=env).decode(),'Toolchain differs')
    info=lambda p,k:b.run('modinfo','-F',k,p,env=env).decode().strip()
    imp=lambda p:import_map(b.run('modprobe','--dump-modversions',p,env=env),rows)
    oi=imp(oldko);fields=('name','vermagic','depends','softdep','firmware','parm','signer','sig_id','sig_key','sig_hashalgo');meta={k:info(oldko,k) for k in fields};need(meta['name']=='scsc_wlan' and meta['vermagic']==h.VERMAGIC,'WLAN ABI identity differs')
    need(shutil.disk_usage(b.BASE).free>=12*1024**3,'Need 12 GiB free for isolated source and prepared output')
    work=Path(tempfile.mkdtemp(prefix='r3-wlan-legacy-',dir=b.BASE));tree=work/'vendor-src';out=work/'build';out.mkdir();log=work/'build.log';report['work']=str(work)
    note=lambda s:print(s,flush=True);note('WORK '+str(work))
    try:
        b.git(b.S,'worktree','add','--detach',tree,b.HEAD);b.git(tree,'apply','--index','--binary','-',data=delta)
        need(b.git(tree,'diff','--binary','HEAD')==delta,'Source clone differs')
        for n,v in new.items():
            p=tree/DIR/n;need(p.resolve()==tree.resolve()/DIR/n and p.read_bytes()==src[n],'Clone source differs '+n)
            if v!=src[n]:p.write_bytes(v)
        (work/'candidate-source.patch').write_bytes(b.git(tree,'diff','--binary'))
        need(set(b.git(tree,'diff','--name-only').decode().splitlines())=={DIR+'/reg_info.c',DIR+'/mgt.c'},'Unexpected source edit')
        (out/'.config').write_bytes(cfg);cmd=['make','-C',str(tree),'O='+str(out),*b.FLAGS]
        b.build(cmd+['olddefconfig'],env,log,note);need((out/'.config').read_bytes()==cfg,'Config changed')
        b.build(cmd+['-j2','modules_prepare'],env,log,note);need((out/'.config').read_bytes()==cfg and b.digest(out/'include/config/kernel.release')==b.HASHES['include/config/kernel.release'],'Prepared ABI differs')
        (out/'Module.symvers').write_bytes(filtered)
        b.build(cmd+['M='+str(tree/DIR),'-j2','modules'],env,log,note)
        need((out/'.config').read_bytes()==cfg and (out/'Module.symvers').read_bytes()==filtered and b.digest(out/'include/config/kernel.release')==b.HASHES['include/config/kernel.release'],'Build inputs changed')
        ko=tree/DIR/'scsc_wlan.ko';need(ko.is_file() and not ko.is_symlink(),'New WLAN module absent');ex=h.symbols((tree/DIR/'Module.symvers').read_bytes());need(all(own(v[1]) for v in ex.values()) and {k:(v[0],v[2]) for k,v in ex.items()}==oldexp,'Export ABI differs')
        ni=imp(ko);need(ni==oi and all(info(ko,k)==v for k,v in meta.items()),'Import set or module metadata changed')
        elf=b.run(b.LLVM/'llvm-readelf','-h',ko,env=env).decode();need('AArch64' in elf and 'REL (Relocatable file)' in elf,'ELF differs')
        need(b.check_baseline()==delta,'Original baseline changed');need(all((tree/DIR/n).read_bytes()==v for n,v in new.items()),'Candidate source changed')
        dest=work/'candidate';dest.mkdir();full=dest/'scsc_wlan.full.ko';compact=dest/'scsc_wlan.ko';shutil.copyfile(ko,full);b.run(b.LLVM/'llvm-strip','--strip-debug','-o',compact,full,env=env)
        need(imp(compact)==oi and all(info(compact,k)==v for k,v in meta.items()),'Stripped module ABI differs')
        report.update(status='HOST_BUILD_ABI_PASS_NOT_FOR_INSTALL',imports=len(ni),exports=len(ex),release=h.REL,files={p.name:[p.stat().st_size,b.digest(p)] for p in (full,compact)},original_db_sha256=DB_SHA,limits='Legacy layout only; no regulatory semantics, country activation, RF, association or board runtime acceptance. No installation authorized.')
        (dest/'ready.json').write_text(json.dumps(report,indent=2)+'\n');note(report['status'])
    except Exception:
        if log.is_file():
            with log.open('rb') as f:f.seek(max(0,log.stat().st_size-5000));report['build_tail']=f.read().decode(errors='replace')
        raise

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');start=time.monotonic();out=P/('e850-wlan-legacy-parser-build-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();report={'status':'STOP','scope':'HOST_ONLY_NO_BOARD_OR_RF_CHANGE'};rc=1
    try:build(P,report);rc=0
    except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);print('STOP:',ex,flush=True)
    report['total_seconds']=round(time.monotonic()-start,2);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:z.write(out/'summary.json','summary.json')
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD:',dst,'; keep candidate locally; do not install',flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

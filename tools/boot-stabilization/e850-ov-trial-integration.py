#!/usr/bin/env python3
"""Reviewed components for the future OV trial controller, NOT a runnable controller.
No entrypoint invokes hardware. The caller must establish independent recovery,
current boot state and specific operator approval before binding UART/ACM.
"""
import hashlib, io, json, os, re, struct, zipfile
from pathlib import Path

LOG_SHA='4857da21f8280066d7427c172fed82dae50a0009e02bd0749c490d7dbc14e2a5'
PAYLOAD_ID=[20754,'9cd89836290bf45308c77738b1bbf24520f77efca1e612f514ac0f4bb0899d54']
PREP_SHA='7c3516527b66f26ce6044d19a5a801b59b9f7289c19abedd872a301faba54177'
RESUME_SHA='0057cc7370e38393caeb386ab473a93b8cd9312db1a0823582725870d5dcb492'
BOOT_FILES=(('/boot/Image-r3',0x80000000,46926148,'7ab0f2cf'),('/boot/e850-residual-trial/ov5647.dtb',0x8c000000,161460,'f1456b16'),('/boot/e850-r3-tmu-trial/trial-initramfs.cpio.gz',0x8c300000,2764600,'1eb20199'))
EXTRA=' systemd.mask=e850-platform.service e850.residual_trial=ov5647'
ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'


def need(v,m):
    if not v:raise RuntimeError(m)
def ident(b):return [len(b),hashlib.sha256(b).hexdigest()]
def read_log(b):
    need(ident(b)==[369,LOG_SHA],'Actual preparation log differs')
    lines=b.decode().splitlines();need(len(lines)==5 and lines[0]=='ACTUAL_STAGING_RECORD_AND_PROFILE_PASS' and lines[1]=='OV_STARTUP_CAPTURE_PAYLOAD_PREPARED_NOT_FOR_ACTIVATION /mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw' and json.loads(lines[2].removeprefix('PAYLOAD '))==PAYLOAD_ID and lines[3]=='HOST_ONLY_COMPLETE; no target I/O; boot/transport/restore controller still required' and lines[4]=='RESULT /mnt/c/Users/Public/e850-ov-acceptance-_31n2nqw.log','Preparation log contract')
    return PAYLOAD_ID.copy()

def verify_profile(prof,plan,saved):
    need(prof['kind']=='VOLATILE_TRIAL_NOT_AUTHORIZED' and prof['sensor']=='ov5647' and prof['saved_environment']=='unchanged; no saveenv','Wrong trial')
    need(prof['uboot_args']==saved['bootargs']+EXTRA and prof['linux_args']==plan['bootargs'] and prof['linux_args'].endswith(' '+prof['uboot_args']),'Trial args differ')
    need(tuple((f['target_path'],int(f['load_address'],16),f['bytes'],f['crc32']) for f in prof['boot_files'])==BOOT_FILES,'Boot file identity differs')
    need(saved['e850_fdt']=='fdt addr 0x8c000000 && fdt resize 0x1000 && fdt set /chosen bootargs "${bootargs}"' and saved['fdt_high']==saved['initrd_high']=='0x90000000','Saved FDT contract')
    need(len(plan['modules'])==21 and len({v['name'] for v in plan['modules']})==21,'Plan inventory')
    return prof['uboot_args']

def configure_extended_args(a,fd,resume,args):
    original=resume.ARGS
    try:
        resume.ARGS=args
        parts=resume.pieces(args)
    finally:resume.ARGS=original
    prefix='r'+os.urandom(2).hex();keys=[prefix+str(i) for i in range(len(parts))]
    groups=[prefix+'g'+str(i) for i in range((len(keys)+3)//4)]
    combined=prefix+'a';fdt=prefix+'f'
    def cmd(c):
        need(len(c.encode('ascii'))<=150,'New U-Boot command exceeds bound');return a.command(fd,c)
    def expr(ks):return ' '.join('${'+k+'}' for k in ks)
    def compare(k,v,yes,no):
        resume.exact_marker(cmd(f'if test "${{{k}}}" = "{v}"; then echo {yes}; else echo {no}; fi'),yes,no)
    # Every <=57-char piece is checked by exact readback; each group has
    # <=4 pieces and is checked against independently expanded pieces.
    # Verify the combined string against the verified groups, not a long echo.
    for k,v in zip(keys,parts):
        cmd(f"setenv {k} '{v}'");need(a.read_env_value(cmd('printenv '+k),k)==v,'Argument chunk differs '+k)
    for i,k in enumerate(groups):
        value=expr(keys[4*i:4*i+4]);cmd('setenv '+k+' "'+value+'"');compare(k,value,'RG_OK','RG_BAD')
    value=expr(groups);cmd('setenv '+combined+' "'+value+'"');compare(combined,value,'RA_OK','RA_BAD')
    cmd('setenv bootargs "${'+combined+'}"');compare('bootargs','${'+combined+'}','BA_OK','BA_BAD');a.ARGS=[args]
    resume.exact_marker(cmd('if run e850_fdt; then echo E850_FDT_PASS; else echo E850_FDT_FAIL; fi'),'E850_FDT_PASS','E850_FDT_FAIL')
    a.verify_header(cmd('fdt header'))
    resume.exact_marker(cmd('if fdt get value '+fdt+' /chosen bootargs; then echo FA_OK; else echo FA_BAD; fi'),'FA_OK','FA_BAD')
    compare(fdt,'${'+combined+'}','FBA_OK','FBA_BAD')
    for k in keys+groups+[combined,fdt]:cmd('setenv '+k)
    a.note('GROUPED_SHORT_BOOTARGS_AND_FDT_EXACT_PASS; volatile only')

def configure_loaded(a,fd,resume,prof,plan,saved):
    """After external fresh-window/identity/recovery guard, load and check only.
    Does not issue booti, reboot, reset or saveenv; separate approval required.
    Reuse exact prior pieces() and marker parser; split the extended args
    into checked groups to retain the 150-byte UART command limit.
    """
    args=verify_profile(prof,plan,saved)
    need(ident(Path(resume.__file__).read_bytes())[1]==RESUME_SHA,'Original short-args helper differs')
    need(resume.ARGS==saved['bootargs'],'Previous saved-args anchor differs')
    for path,addr,size,crc in BOOT_FILES:
        text=a.command(fd,f'ext4load mmc 0:18 {addr:x} {path}',60)
        need(re.search(r'\b'+str(size)+r' bytes read\b',text),'Load size mismatch '+path)
        a.check_crc(a.command(fd,f'crc32 {addr:x} {size:x}'),addr,size,crc)
    configure_extended_args(a,fd,resume,args)
    for i,v in enumerate((0,1,2,3,256,257,258,259)):
        text=a.command(fd,f'fdt print /cpus/cpu@{i:04d} reg').replace('\r','')
        need(re.findall(r'(?m)^reg = <0x00000000 0x([0-9a-fA-F]{8})>\s*$',text)==[f'{v:08x}'],'PSCI CPU map differs')
    for key in ('fdt_high','initrd_high'):
        need(a.read_env_value(a.command(fd,'printenv '+key),key)=='0x90000000','Address guard differs')
    a.verify_header(a.command(fd,'fdt header'))
    # Candidate already has the corrected PSCI properties. No DT remapping.
    a.note('OV_TRIAL_LOAD_CRC_SHORT_ARGS_PSCI_PASS; not booted')
    return 'booti 0x80000000 0x8c300000:0x2a2f38 0x8c000000'

def verify_cycle(meta,sample):
    need(meta['rc']==0 and meta['errors']==[] and meta['leader_indices']==meta['vc_indices']==list(range(4)),'Capture or drain metadata failed')
    fs=meta['frames'];need(len(fs)==4 and [f['buffer'] for f in fs]==list(range(4)) and len({f['pixel_sha256'] for f in fs})==4,'Frame identities differ')
    need(all(f['size']==768000 and f['flags']==0x4000 and f['bytesused']==0 and 0<=f['min']<f['max']<=1023 for f in fs),'Frame flags/allocation/pixel range differs')
    hits=[f for f in fs if f['sha256']==ident(sample)[1]];need(len(hits)==1 and len(sample)==768000,'Sample identity differs')
    pixels=sample[:614400];need(not any(sample[614400:]) and all(x<=1023 for x, in struct.iter_unpack('<H',pixels)) and ident(pixels)[1]==hits[0]['pixel_sha256'],'RAW format or pixel hash differs')
    return {f['pixel_sha256'] for f in fs}

def verify_cycles(cycles):
    need(len(cycles)==2,'Two independent cycles required');p=[verify_cycle(m,b) for m,b in cycles];need(len(p[0]|p[1])==8,'Duplicate pixels across cycles')
    return True

# Deliberately no executable hardware entrypoint. The future integration must
# still bind the existing state/serial guard, one approved volatile boot,
# startup authorization, monitored capture, result transfer, and separately
# approved orderly restoration; never restore automatically after a fault.
if __name__=='__main__':
    raise SystemExit('HOLD: integration components only; no board operation authorized')

#!/usr/bin/env python3
"""STEP46 verify-resume: reuse acknowledged RAM payload, no retransmission/load."""
import base64, hashlib, os, re, sys, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
TAG='20261209-005716-0c960f'
LOG_SHA='f8bcf662254d2e5bd6ae401f6e3b65a1913d54224170d0e3e1c38e40105b83e5'
STAGE='/e850-thermal-stage-resume-'+TAG
BS=16384
AWK='BEGIN{t="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"}{n=length($0);if(n%4)exit 1;for(i=1;i<=n;i+=4){for(j=0;j<4;j++)v[j]=index(t,substr($0,i+j,1))-1;printf "%c",v[0]*4+int(v[1]/16);if(v[2]>=0)printf "%c",(v[1]%16)*16+int(v[2]/4);if(v[3]>=0)printf "%c",(v[2]%4)*64+v[3]}}'


def need(ok,msg):
    if not ok:raise RuntimeError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def load(n,h):
    p=P/n;b=p.read_bytes();need(sha(b)==h,'Helper identity mismatch: '+n)
    m=types.ModuleType(n.replace('-','_'));m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m


def prior_ok(t):
    lines=t.splitlines();expected=list(range(256,9891,256))+[9891]
    seen=[int(x) for x in re.findall(r'(?m)^\[HOST\] TRANSFER_CHUNKS (\d+)/9891$',t)]
    required=('[HOST] PRIOR_PAYLOAD_REUSED_PASS; three member hashes verified; no rebuild','[HOST] RAM_STAGE_GUARD_PASS','[HOST] STAGE_DIR_CREATED','[HOST] FAILED_PHASE=VERIFY_1 CHUNK=9891','[HOST] sh: base64: not found','[HOST] ACM_STOP: Target query failed','[HOST] RC=1','[HOST] STOP: RAM staging not confirmed; no retry or forced power cut')
    return seen==expected and all(x in lines for x in required) and bool(re.search(r'(?m)^\[HOST\] E850_RES_[0-9a-f]{10} 127$',t)) and not any(x.startswith(('[HOST] ARCHIVE_TRANSFER_HASH_PASS','[HOST] STEP46_RESUME_RAM_STAGE_PASS')) for x in lines)


def ps_code(r,m,args,meta,encoded):
    stage=STAGE;src=stage+'/payload.b64';old=stage+'/thermal.tar.gz';dst=stage+'/thermal-verified.tar.gz'
    guards,checks=r.commands(m,args,stage,meta)
    template=r.ps_code(None,m,args,stage,'unused',9891,meta)
    anchor="    $phase='PROMPT_RECOVERY'\n";tail='}catch{\n'
    need(template.count(anchor)==template.count(tail)==1,'Transport template changed')
    ps=template.split(anchor,1)[0]+"    $phase='PROMPT_CHECK'\n    $p.Write([string][char]13)\n    Write-Output (Receive '(?m)^/ #\\s*$' 20)\n"
    def lit(s):return "'"+s.replace("'","''")+"'"
    def array(cmds):
        need(all(len(c)<=600 and '\n' not in c for c in cmds),'Oversized query group')
        return '@('+','.join(lit(c) for c in cmds)+')'
    def group(cmds,phase):
        nonlocal ps
        expr='$guards' if cmds is guards else array(cmds)
        ps+="$phase="+lit(phase)+"\nforeach($c in "+expr+"){Write-Output (Query $c)}\n"
    def filehash(p,h):return 'h=$(/bin/busybox sha256sum '+p+') && test "${h%% *}" = '+h
    def size(p,n):return 'test "$(/bin/busybox wc -c < '+p+')" -eq '+str(n)
    def regular(p):return 'test -f '+p+' && test ! -L '+p
    def absent(p):return 'test ! -e '+p+' && test ! -L '+p
    awk="/bin/busybox awk '"+AWK+"'"
    bb='/bin/busybox base64 -d'
    ps+='$guards='+array(guards)+'\n'
    group(guards,'PREFLIGHT')
    group(['test -d '+stage+' && test ! -L '+stage,regular(src),size(src,len(encoded)),filehash(src,sha(encoded)),regular(old)+' && test ! -s '+old,absent(dst)]+[absent(stage+'/'+Path(n).name) for n in m.FIRST]+['echo EXISTING_RAM_PAYLOAD_HASH_PASS'],'EXISTING_PAYLOAD')
    mode='a=$(/bin/busybox --list) && if printf "%s\\n" "$a" | /bin/busybox grep -qx base64; then echo DECODER_BUSYBOX_BASE64; else echo DECODER_AWK; fi'
    ps+="$phase='DECODER_SELECT'\n$mode=Query "+lit(mode)+"\nWrite-Output $mode\n"
    def sample(dec,b):
        v=base64.b64encode(b).decode()
        return '(set -o pipefail && h=$(printf %s '+v+' | '+dec+' | /bin/busybox sha256sum) && test "${h%% *}" = '+sha(b)+')'
    probes=[b'\x00\x01\x7f\x80\xfe\xff\x0a',b'\xff\x00\x80\x7f\x01\xfe\x0d\x0a']
    ps+="if($mode -match '(?m)^DECODER_BUSYBOX_BASE64$'){\n"
    group([sample(bb,b) for b in probes]+['echo DECODER_BINARY_PROBE_PASS'],'BASE64_PROBE')
    group(['(set -C && '+bb+' '+src+' > '+dst+')'],'DECODE_BASE64')
    ps+="}elseif($mode -match '(?m)^DECODER_AWK$'){\n"
    group([sample(awk,b) for b in probes]+['echo DECODER_BINARY_PROBE_PASS'],'AWK_PROBE')
    group(['(set -C && : > '+dst+')'],'DECODE_CREATE')
    count=(len(encoded)+BS-1)//BS
    cmd='(set -o pipefail && /bin/busybox dd if='+src+' bs='+str(BS)+' skip=__I__ count=1 | '+awk+' >> '+dst+')'
    need(len(cmd)<=600,'AWK block query too long')
    ps+="$phase='DECODE_AWK'\nfor($i=0;$i -lt "+str(count)+";$i++){\n$null=Query ("+lit(cmd)+".Replace('__I__',[string]$i))\nif(($i+1)%32 -eq 0 -or $i+1 -eq "+str(count)+"){Write-Output ('DECODE_BLOCKS '+($i+1)+'/'+"+lit(str(count))+")}\n}\n}else{throw 'Unknown decoder selection'}\n"
    group([regular(dst),size(dst,r.PACK_SIZE),'/bin/busybox sha256sum '+dst,filehash(dst,r.PACK_SHA),'echo ARCHIVE_TRANSFER_HASH_PASS','/bin/busybox tar -tzf '+dst],'VERIFY_ARCHIVE')
    group([absent(stage+'/'+Path(n).name) for n in m.FIRST]+['/bin/busybox tar -xzf '+dst+' -C '+stage],'EXTRACT')
    group(checks,'VERIFY_MEMBERS')
    group(guards,'POSTFLIGHT')
    ps+="Write-Output 'RAM_THERMAL_STAGE_COMPLETE'\n"+tail+template.split(tail,1)[1]
    # Compact repeated literals; expand before the inherited serial length check.
    anchor='    if($cmd.Length -gt 600)'
    need(ps.count(anchor)==1 and ps.count(AWK)>=3,'Query template changed')
    ps=ps.replace(stage,'__STAGE__').replace(AWK,'__AWK__')
    ps=ps.replace(anchor,"    $cmd=$cmd.Replace('__STAGE__',"+lit(stage)+").Replace('__AWK__',"+lit(AWK)+")\n"+anchor)
    return ps


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-thermal-verify-resume-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path))
            r=load('e850-r3-thermal-stage-resume.py','5f6ee398602784e2aa6953839c4e69fd671685ae53bfef9d742c986d56faa4c2')
            m=r.load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c')
            w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3')
            a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            t=m.checked(P/('e850-r3-thermal-stage-resume-'+TAG+'.log'),LOG_SHA).decode(errors='replace');need(prior_ok(t),'Prior full transfer/decoder failure not established')
            args,meta=m.evidence(m.checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w)
            encoded=b''.join((P/('e850-thermal-stage-'+r.OLD+'.b64')).read_bytes().splitlines());packed=base64.b64decode(encoded,validate=True);r.verify_payload(packed,m,meta)
            need(base64.b64encode(packed)==encoded and len(encoded)==5063712,'Canonical payload mismatch')
            need(b''.join((P/('e850-thermal-stage-resume-'+TAG+'.b64')).read_bytes().splitlines())==encoded,'Prior transfer input changed')
            a.note('LOCAL_PAYLOAD_IDENTITY_PASS bytes='+str(len(encoded))+' SHA256='+sha(encoded))
            ps=ps_code(r,m,args,meta,encoded);need(len(base64.b64encode(ps.encode('utf-16-le')))<24000,'Transport command too large')
            need(input('Verify existing RAM payload and decode/extract only. No retransmission or module load. Type VERIFY-THERMAL: ')=='VERIFY-THERMAL','Not approved')
            rc,out=m.transport(a,ps)
            need(rc==0 and all(re.search(r'(?m)^'+v+r'\s*$',out) for v in ('EXISTING_RAM_PAYLOAD_HASH_PASS','DECODER_BINARY_PROBE_PASS','ARCHIVE_TRANSFER_HASH_PASS','THERMAL_STAGE_HASHES_PASS','RAM_THERMAL_STAGE_COMPLETE')),'RAM verification not confirmed')
            for n in m.FIRST:need(re.search(r'(?m)^'+meta[n]['sha256']+r'\s+'+re.escape(STAGE+'/'+Path(n).name)+r'\s*$',out),'Target hash missing: '+n)
            x=w.load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d');need(w.guard(x.query(a,w.Q,ram=True),args),'Post-stage RAM guard failed')
            a.note('STEP46_VERIFY_RESUME_RAM_STAGE_PASS '+STAGE+'; no retransmission, module load or reboot')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; no retry or forced power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

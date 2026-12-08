#!/usr/bin/env python3
"""STEP46 octal-resume: preserve verified RAM payload; ASCII-only AWK + shell printf."""
import base64, gzip, hashlib, io, os, re, sys, tarfile, time
from pathlib import Path
P=Path('/mnt/c/Users/Public')
TAG='20261209-015427-579566'
LOG_SHA='11286b94082ceabf6d33a5d510350a1fc35aa70dca3e2ad806452f44ec871b61'
B64_SHA='ae7af39f8e9bbf3fea28679619ff7de77032c333ef81374a48e0a2b33ecaaba1'
V_SHA='9a34e95a7a2bc9e431a01a65539230f881d792e2eecf8eb55242fe1ff8683cb0'
BS=16384
FN='e850_d46oct_579566'
AWK=r'BEGIN{t="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"}{n=length($0);if(n%4)exit 1;for(i=1;i<=n;i+=4){for(j=0;j<4;j++)v[j]=index(t,substr($0,i+j,1))-1;printf "\\0%03o",v[0]*4+int(v[1]/16);if(v[2]>=0)printf "\\0%03o",(v[1]%16)*16+int(v[2]/4);if(v[3]>=0)printf "\\0%03o",(v[2]%4)*64+v[3]}}'


def need(ok,msg):
    if not ok:raise RuntimeError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def prior_ok(t):
    lines=t.splitlines()
    required=('[HOST] LOCAL_PAYLOAD_IDENTITY_PASS bytes=5063712 SHA256='+B64_SHA,'[HOST] RAM_STAGE_GUARD_PASS','[HOST] EXISTING_RAM_PAYLOAD_HASH_PASS','[HOST] DECODER_AWK','[HOST] FAILED_PHASE=AWK_PROBE CHUNK=0','[HOST] ACM_STOP: Target query failed','[HOST] RC=1','[HOST] STOP: RAM verification not confirmed; no retry or forced power cut')
    return all(x in lines for x in required) and not any(x.startswith(('[HOST] DECODER_BINARY_PROBE_PASS','[HOST] ARCHIVE_TRANSFER_HASH_PASS','[HOST] DECODE_BLOCKS','[HOST] STEP46_VERIFY_RESUME_RAM_STAGE_PASS')) for x in lines) and bool(re.search(r'(?m)^\[HOST\] E850_RES_[0-9a-f]{10} 1$',t.split('[HOST] FAILED_PHASE=AWK_PROBE CHUNK=0',1)[1]))


def sample_archive():
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode='w',format=tarfile.USTAR_FORMAT) as t:
        data=b'E850\x00\xff';i=tarfile.TarInfo('probe');i.size=len(data);t.addfile(i,io.BytesIO(data))
    return gzip.compress(b.getvalue(),compresslevel=3,mtime=0)


def definition():
    return FN+"() { local s; s=$(LC_ALL=C /bin/busybox awk '"+AWK+"') && printf '%b' \"$s\"; }"


def probe_cmd(feed,digest,label):
    return '(set -o pipefail && h=$('+feed+' | '+FN+' | /bin/busybox sha256sum) && printf "'+label+' %s\\n" "$h" && test "${h%% *}" = '+digest+')'


def decode_plan(v,encoded):
    src=v.STAGE+'/payload.b64';dst=v.STAGE+'/thermal-verified.tar.gz'
    samples=[bytes(range(256)),b'\xff\x00\x80\x7f\x01\xfe\x0d\x0a',b'\x00\x01\x7f\x80\xfe\xff']
    setup=[definition()]
    # Record the old method's actual digest and status; this known-failed probe is diagnostic only.
    legacy="echo LEGACY_AWK_PROBE; (set -o pipefail && printf %s AAF/gP7/Cg== | /bin/busybox awk '"+v.AWK+"' | /bin/busybox sha256sum); rc=$?; echo LEGACY_AWK_RC=$rc; true"
    probes=[probe_cmd('printf %s '+base64.b64encode(b).decode(),sha(b),'OCTAL_SAMPLE_'+str(len(b))) for b in samples]
    count=(len(encoded)+BS-1)//BS
    for i in (0,count-1):
        b=encoded[i*BS:(i+1)*BS]
        feed='/bin/busybox dd if='+src+' bs='+str(BS)+' skip='+str(i)+' count=1'
        probes.append(probe_cmd(feed,sha(base64.b64decode(b,validate=True)),'OCTAL_PAYLOAD_BLOCK_'+str(i)))
    tiny=base64.b64encode(sample_archive()).decode()
    probes.append('(set -o pipefail && s=$(printf %s '+tiny+' | '+FN+' | /bin/busybox tar -tzf -) && printf "TAR_PROBE %s\\n" "$s" && test "$s" = probe)')
    probes.append('echo DECODER_BINARY_PROBE_PASS')
    create='(set -C && : > '+dst+')'
    block='(set -o pipefail && /bin/busybox dd if='+src+' bs='+str(BS)+' skip=__I__ count=1 | '+FN+' >> '+dst+')'
    need(all(len(c)<=600 and '\n' not in c for c in [legacy]+setup+probes+[create,block]),'Oversized decoder query')
    return legacy,setup,probes,create,block,count


def ps_code(v,r,m,args,meta,encoded):
    # Retain the exact prior short guards, existing-payload SHA checks, extraction and postflight.
    ps=v.ps_code(r,m,args,meta,encoded)
    start="$phase='DECODER_SELECT'\n";end="$phase='VERIFY_ARCHIVE'\n"
    need(ps.count(start)==ps.count(end)==1,'Prior decoder template changed')
    pre=ps.split(start,1)[0];post=end+ps.split(end,1)[1]
    legacy,setup,probes,create,block,count=decode_plan(v,encoded)
    def lit(s):return "'"+s.replace("'","''")+"'"
    def compact(s):return s.replace(v.STAGE,'__STAGE__').replace(v.AWK,'__AWK__')
    def group(cmds,phase):return "$phase="+lit(phase)+"\nforeach($c in @("+','.join(lit(compact(c)) for c in cmds)+")){Write-Output (Query $c)}\n"
    mid=group([legacy],'LEGACY_DIAGNOSTIC')+group(setup,'OCTAL_DEFINE')+group(probes,'OCTAL_PROBE')+group([create],'DECODE_CREATE')
    mid+="$phase='DECODE_OCTAL'\nfor($i=0;$i -lt "+str(count)+";$i++){\n$null=Query ("+lit(compact(block))+".Replace('__I__',[string]$i))\nif(($i+1)%32 -eq 0 -or $i+1 -eq "+str(count)+"){Write-Output ('DECODE_BLOCKS '+($i+1)+'/'+"+lit(str(count))+")}\n}\n"
    ps=(pre+mid+post).replace('__STAGE__','~S~').replace('__AWK__','~W~')
    pairs=(('~B~','/bin/busybox'),('~A~','thermal-verified.tar.gz'),('~D~',FN))
    anchor='    if($cmd.Length -gt 600)'
    need(ps.count(anchor)==1 and all(k not in ps for k,_ in pairs),'Compaction anchor mismatch')
    for k,value in pairs:ps=ps.replace(value,k)
    expansion='    $cmd=$cmd'+''.join('.Replace('+lit(k)+','+lit(value)+')' for k,value in pairs)+'\n'
    return ps.replace(anchor,expansion+anchor)


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    path=P/('e850-r3-thermal-octal-resume-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with path.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(path))
            import types
            p=P/'e850-r3-thermal-verify-resume.py';raw=p.read_bytes();need(sha(raw)==V_SHA,'Prior helper identity mismatch')
            v=types.ModuleType('verify_resume');v.__file__=str(p);exec(compile(raw,str(p),'exec'),v.__dict__)
            r=v.load('e850-r3-thermal-stage-resume.py','5f6ee398602784e2aa6953839c4e69fd671685ae53bfef9d742c986d56faa4c2')
            m=r.load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c')
            w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3')
            a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            t=m.checked(P/('e850-r3-thermal-verify-resume-'+TAG+'.log'),LOG_SHA).decode(errors='replace');need(prior_ok(t),'Previous verified-payload/AWK failure not established')
            need(v.prior_ok(m.checked(P/('e850-r3-thermal-stage-resume-'+v.TAG+'.log'),v.LOG_SHA).decode(errors='replace')),'Previous transfer evidence changed')
            args,meta=m.evidence(m.checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w)
            encoded=b''.join((P/('e850-thermal-stage-'+r.OLD+'.b64')).read_bytes().splitlines());packed=base64.b64decode(encoded,validate=True);r.verify_payload(packed,m,meta)
            need(base64.b64encode(packed)==encoded and len(encoded)==5063712 and sha(encoded)==B64_SHA,'Canonical payload identity mismatch')
            need(b''.join((P/('e850-thermal-stage-resume-'+v.TAG+'.b64')).read_bytes().splitlines())==encoded,'Prior transfer input changed')
            a.note('LOCAL_PAYLOAD_IDENTITY_PASS bytes='+str(len(encoded))+' SHA256='+sha(encoded))
            ps=ps_code(v,r,m,args,meta,encoded);need(len(base64.b64encode(ps.encode('utf-16-le')))<24000,'Transport command too large')
            need(input('Decode existing verified RAM payload with octal probes; no transfer or module load. Type OCTAL-THERMAL: ')=='OCTAL-THERMAL','Not approved')
            rc,out=m.transport(a,ps)
            need(rc==0 and all(re.search(r'(?m)^'+k+r'\s*$',out) for k in ('EXISTING_RAM_PAYLOAD_HASH_PASS','DECODER_BINARY_PROBE_PASS','ARCHIVE_TRANSFER_HASH_PASS','THERMAL_STAGE_HASHES_PASS','RAM_THERMAL_STAGE_COMPLETE')),'RAM verification not confirmed')
            for n in m.FIRST:need(re.search(r'(?m)^'+meta[n]['sha256']+r'\s+'+re.escape(v.STAGE+'/'+Path(n).name)+r'\s*$',out),'Target hash missing: '+n)
            x=w.load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d');need(w.guard(x.query(a,w.Q,ram=True),args),'Post-stage RAM guard failed')
            a.note('STEP46_OCTAL_RESUME_RAM_STAGE_PASS '+v.STAGE+'; no retransmission, module load or reboot')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; no retry or forced power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(path))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

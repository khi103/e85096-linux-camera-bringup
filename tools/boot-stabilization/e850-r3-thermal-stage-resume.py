#!/usr/bin/env python3
"""STEP46 resume: recover read-only prompt, short guards, verified RAM transfer."""
import base64, hashlib, io, os, re, subprocess, sys, tarfile, time, types
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OLD='20261209-004718-ecbfe6'
OLD_SHA='96b2bd9160fa6d833b18a76b4bd1588f24587528ec7d8f566486dd59ac75023e'
PACK_SHA='c4635aefc9f77f6980a7d1c0789a4bea624387f58cee3f84a211ba1e91a02257'
PACK_SIZE=3797782
CHUNK=512


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def sha(b):return hashlib.sha256(b).hexdigest()


def load(n,h):
    p=P/n;b=p.read_bytes();need(sha(b)==h,'Helper identity mismatch: '+n)
    m=types.ModuleType(n.replace('-','_'));m.__file__=str(p);exec(compile(b,str(p),'exec'),m.__dict__);return m


def prior_ok(t):
    lines=t.splitlines()
    return all(v in lines for v in ('[HOST] THERMAL_PHASE_PACKAGE_PASS bytes=3797782 SHA256='+PACK_SHA,'[HOST] EMS_ECS_SOURCE_CAPTURE_COMPLETE; manual review before module load','[HOST] FAILED_PHASE=PREFLIGHT CHUNK=0','[HOST] ACM_STOP: COM12 response timeout; no retry','[HOST] STOP: RAM transfer not confirmed; no retry or forced power cut')) and not any(v.startswith(('[HOST] STEP46_THERMAL_RAM_STAGE_PASS','[HOST] TRANSFER_CHUNKS','[HOST] ARCHIVE_TRANSFER_HASH_PASS')) for v in lines)


def verify_payload(packed,m,meta):
    need(len(packed)==PACK_SIZE and sha(packed)==PACK_SHA,'Prior compressed payload mismatch')
    with tarfile.open(fileobj=io.BytesIO(packed),mode='r:gz') as t:
        members=t.getmembers();need(len(members)==3 and {v.name for v in members}=={Path(n).name for n in m.FIRST} and all(v.isfile() for v in members),'Payload inventory mismatch')
        for n in m.FIRST:
            b=t.extractfile(Path(n).name).read();need(len(b)==meta[n]['bytes'] and sha(b)==meta[n]['sha256'],'Payload member mismatch: '+n)


def commands(m,args,stage,meta):
    guards=m.guard_command(args).split(' && ')
    need(len(guards)==23 and guards[-1]=='echo RAM_STAGE_GUARD_PASS','Prior guard layout mismatch')
    checks=m.verify_command(stage,meta).split(' && ')
    return guards,checks


def ps_code(a,m,args,stage,win,count,meta):
    guards,checks=commands(m,args,stage,meta)
    def lit(s):return "'"+s.replace("'","''")+"'"
    def q(cmd):
        need(len(cmd)<=600 and '\n' not in cmd,'Oversized diagnostic command')
        return 'Write-Output (Query '+lit(cmd)+')\n'
    def array(items):
        need(all(len(v)<=600 and '\n' not in v for v in items),'Oversized diagnostic command')
        return '@('+','.join(lit(v) for v in items)+')'
    def group(expr,label):
        return '$j=0;foreach($c in '+expr+'){ $j++;$phase='+lit(label+'_')+'+$j;Write-Output (Query $c) }\n'
    ps=r'''$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$p=$null;$script:partial='';$phase='OPEN';$i=0
function Receive([string]$pattern,[int]$seconds){
    $script:partial='';$sw=[Diagnostics.Stopwatch]::StartNew()
    do{
        $script:partial+=$p.ReadExisting()
        if($script:partial.Length -gt 65536){throw 'Response exceeded bound'}
        $clean=$script:partial -replace '\x1b\[[0-9;?]*[A-Za-z]','' -replace '\r',''
        if($clean -match $pattern){return $clean}
        Start-Sleep -Milliseconds 10
    }while($sw.Elapsed.TotalSeconds -lt $seconds)
    throw 'COM12 response timeout; no retry'
}
function Query([string]$cmd){
    if($cmd.Length -gt 600){throw 'Command exceeds short-line bound'}
    $m='E850_RES_'+[guid]::NewGuid().ToString('N').Substring(0,10)
    $p.Write(($cmd+'; printf ''\n%s %s\n'' '+$m+' "$?"')+[char]13)
    $s=Receive ('(?m)^'+$m+' [0-9]+\n[\s\S]*^/ #\s*$') 30
    if($s -notmatch ('(?m)^'+$m+' 0$')){throw 'Target query failed'}
    return $s
}
try{
    $d=@(Get-PnpDevice -PresentOnly -Class Ports -ErrorAction SilentlyContinue | Where-Object {$_.Status -eq 'OK' -and $_.InstanceId -match 'VID_1D6B&PID_0104' -and $_.FriendlyName -match '\(COM12\)$'})
    if($d.Count -ne 1){throw 'Expected COM12 ACM identity not found'}
    $p=New-Object System.IO.Ports.SerialPort('COM12',115200,'None',8,'One')
    $p.ReadBufferSize=65536;$p.WriteTimeout=5000;$p.DtrEnable=$true;$p.RtsEnable=$true;$p.Open()
    $phase='PROMPT_RECOVERY'
    $p.Write([string][char]3);Start-Sleep -Milliseconds 200;$p.Write([string][char]13)
    Write-Output (Receive '(?m)^/ #\s*$' 20)
'''
    ps+='$guards='+array(guards)+'\n'+group('$guards','PREFLIGHT')
    ps+="$phase='GPU_READ_ONLY'\n"+q('echo GPU_MODULES; grep -Ei "mali|gpu|panfrost" /proc/modules || true; echo GPU_NODES; ls -ld /sys/module/mali_kbase /dev/mali* /dev/dri/* 2>&1; true')
    ps+=q('echo GPU_PLATFORM; for p in /sys/bus/platform/devices/*gpu* /sys/bus/platform/devices/*mali* /sys/bus/platform/devices/*g3d*; do [ -e "$p" ] || continue; ls -ld "$p" "$p/driver" 2>&1; done; true')
    ps+="$phase='OLD_STAGE_GUARD'\n"+q('test ! -e /e850-thermal-stage-'+OLD)
    ps+="$phase='CREATE'\n"+q('test ! -e '+stage+' && mkdir -m 700 '+stage+' && echo STAGE_DIR_CREATED')
    ps+="$phase='TRANSFER'\n$chunks=[IO.File]::ReadAllLines("+lit(win)+")\nif($chunks.Count -ne "+str(count)+"){throw 'Host chunk count mismatch'}\n"
    ps+=r'''foreach($chunk in $chunks){
        if($chunk.Length -gt 512 -or $chunk.Length -lt 4 -or $chunk.Length%4 -ne 0 -or $chunk -notmatch '^[A-Za-z0-9+/]+={0,2}$'){throw 'Invalid host chunk'}
        $i++
        $null=Query ("printf '%s' '"+$chunk+"' >> __STAGE__/payload.b64")
        if($i%256 -eq 0 -or $i -eq $chunks.Count){Write-Output ('TRANSFER_CHUNKS '+$i+'/'+$chunks.Count)}
    }
'''.replace('__STAGE__',stage)
    ps+=group(array(['base64 -d '+stage+'/payload.b64 > '+stage+'/thermal.tar.gz','test "$(wc -c < '+stage+'/thermal.tar.gz)" -eq '+str(PACK_SIZE),'sha256sum '+stage+'/thermal.tar.gz','test "$(sha256sum '+stage+'/thermal.tar.gz | cut -d \' \' -f 1)" = '+PACK_SHA,'echo ARCHIVE_TRANSFER_HASH_PASS','tar -xzf '+stage+'/thermal.tar.gz -C '+stage]+checks),'VERIFY')
    ps+=group('$guards','POSTFLIGHT')
    ps+=r'''Write-Output 'RAM_THERMAL_STAGE_COMPLETE'
}catch{
    Write-Output ('FAILED_PHASE='+$phase+' CHUNK='+$i)
    if($phase -eq 'TRANSFER'){Write-Output ('PARTIAL_RESPONSE_LENGTH='+$script:partial.Length+'; payload omitted')}
    else{Write-Output ('PARTIAL_RESPONSE_BEGIN'+"`n"+$script:partial+"`n"+'PARTIAL_RESPONSE_END')}
    Write-Output ('ACM_STOP: '+$_.Exception.Message);exit 1
}finally{if($p -and $p.IsOpen){$p.Close()}}
'''
    return ps


def main():
    need(os.geteuid()!=0 and not sys.argv[1:],'Ordinary WSL user; no sudo or arguments')
    tag=time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex();logpath=P/('e850-r3-thermal-stage-resume-'+tag+'.log')
    with logpath.open('xb') as log:
        def note(s):print(s,flush=True);log.write((s+'\n').encode());log.flush()
        try:
            note('[HOST] LOG: '+str(logpath))
            m=load('e850-r3-thermal-stage.py','5a14f961bb4fd20958ef297927e9fccd5e95bd8ef4d8f4de802a04c90652384c')
            w=m.load('e850-r3-cpu8-workload.py','c12e82665fdd31f10e2592335bea28b49816705bade3ef638dfb9b9a2cc19cb3')
            a=w.load('e850-auto-v2.py','1d1d5938b44e1af9ea5f405f7d66a12f50ca090a834212d985b422e729a79f20');a.LOG=log
            t=m.checked(P/('e850-r3-thermal-stage-'+OLD+'.log'),OLD_SHA).decode(errors='replace');need(prior_ok(t),'Previous preflight failure not established')
            args,meta=m.evidence(m.checked(P/m.PRIOR,m.PRIOR_SHA).decode(errors='replace'),w)
            need(w.guard(t.split('[HOST] echo ACPM_ECT_EVIDENCE;',1)[0],args),'Previous live guard incomplete')
            old=P/('e850-thermal-stage-'+OLD+'.b64');encoded=b''.join(old.read_bytes().splitlines());packed=base64.b64decode(encoded,validate=True);verify_payload(packed,m,meta)
            need(base64.b64encode(packed)==encoded,'Noncanonical prior payload')
            a.note('PRIOR_PAYLOAD_REUSED_PASS; three member hashes verified; no rebuild')
            p=m.S/'kernel/sched/ems/ecs.c';raw=m.checked(p,'e7860e50ca17958ce5fe104ccf9556ec7c133288640b3ec2181a7e3757923811')
            a.note('ECS_PREFIX_SOURCE; prior source hash unchanged; new context before previous excerpt\n'+'\n'.join(f'{i+1}: {v}' for i,v in enumerate(raw.decode(errors='replace').splitlines()[:281])))
            need(input('Recover previous read-only shell with one Ctrl-C; stage verified files in RAM only. Keep cooling and physical access. Type RESUME-THERMAL: ')=='RESUME-THERMAL','Not approved')
            f=P/('e850-thermal-stage-resume-'+tag+'.b64');chunks=[encoded[i:i+CHUNK] for i in range(0,len(encoded),CHUNK)]
            with f.open('xb') as fd:fd.write(b'\n'.join(chunks)+b'\n')
            win=subprocess.check_output(['wslpath','-w',str(f)],text=True,timeout=15).strip();stage='/e850-thermal-stage-resume-'+tag
            a.note('RESUME_SHORT_CHUNKS '+str(len(chunks))+'; keep payload private')
            rc,out=m.transport(a,ps_code(a,m,args,stage,win,len(chunks),meta))
            need(rc==0 and all(re.search(r'(?m)^'+v+r'\s*$',out) for v in ('ARCHIVE_TRANSFER_HASH_PASS','THERMAL_STAGE_HASHES_PASS','RAM_THERMAL_STAGE_COMPLETE')),'RAM staging not confirmed')
            for n in m.FIRST:need(re.search(r'(?m)^'+meta[n]['sha256']+r'\s+'+re.escape(stage+'/'+Path(n).name)+r'\s*$',out),'Target hash missing: '+n)
            x=w.load('e850-r3-cpu2-test.py','73f6be934232d26cbd1f42cec6dd410a3944559b653f83c8d334dcdd51d0ae5d');need(w.guard(x.query(a,w.Q,ram=True),args),'Post-stage RAM guard failed')
            a.note('STEP46_RESUME_RAM_STAGE_PASS '+stage+'; no module load or reboot')
        except (Exception,KeyboardInterrupt) as e:note('[HOST] STOP: '+str(e)+'; no retry or forced power cut');return 1
        finally:note('[HOST] UPLOAD ONLY: '+str(logpath))
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:print('STOP: '+str(e),file=sys.stderr);sys.exit(1)

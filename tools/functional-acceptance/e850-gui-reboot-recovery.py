#!/usr/bin/env python3
"""Resume GUI recovery from the documented old camera teardown, not a live fault bypass."""
import hashlib, io, os, re, sys, types, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OLD='e850-headless-fresh-install.py'
OLD_SHA='32e06414c67f30ac8ba820db25ad8b8b417946901133644bf27ee0a72d1686a2'
RESULT='e850-headless-install-20261214-183210-583c9a.zip'
RESULT_SHA='00b24d54f6da2037b8a1071c173cca9bec21b9e074f21c652f21bcd7004b57a7'
KNOWN_MSG='[@][1][V114][WRN]stream off : queued buffer is not empty(R0, P0, C1)'

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h):
    need(p.is_file() and not p.is_symlink(),'Missing/unsafe '+str(p))
    b=p.read_bytes();need(sha(b)==h,'Identity differs '+p.name);return b

def evidence(root):
    with zipfile.ZipFile(io.BytesIO(checked(root/RESULT,RESULT_SHA))) as z:
        need(z.testzip() is None,'Recovery result CRC')
        k=z.read('previous-camera-fault.kmsg');t=z.read('session.log').decode(errors='strict')
        need(len(k)==210193 and sha(k)=='f52e28d6fb832f320b7a5591cf2a8c6b4cb04c6c7ca379cdaa4850e4dd1caa1e','Old prefix differs')
        need('AssertionError: New fault 2661 '+KNOWN_MSG in t and 'STOP: ACM query failed; no retry; preserve state; no retry/reset' in t,'Old STOP differs')
        need('ORDERLY_REBOOT_REQUEST_SENT' not in t,'Reboot already requested')
        lines=re.findall(r'(?m)^AFTER_KNOWN_STOP ([^\r\n]+)$',t)
        need(len(lines)==6 and [int(v.split(',')[1]) for v in lines]==list(range(2655,2661)),'Teardown records differ')
        return {int(v.split(',')[1]):(v+'\n').encode() for v in lines}

# This function is embedded only in the pre-reboot read-only program.
# It cannot alter any fresh-boot, transfer, or installer fault policy.
CLASSIFY=r'''
def recovery_record(b,n):
    if n in KNOWN_TAIL:
        assert b==KNOWN_TAIL[n],'Historical teardown changed '+str(n)
        return True
    m=re.match(rb'^4,(\d+),(\d+),[^;\n]+;(.*)\n$',b)
    if n==2661:
        assert m and m[3].decode()==KNOWN_MSG and 13860883071<=int(m[2])<=13861873666,'Historical VC0 warning changed'
        return True
    return False
'''
# Check ownership without opening any camera devices. Require it again
# immediately before the actual orderly reboot request via the old controller.
IDLE=r'''
for task in Path('/proc').iterdir():
    if not task.name.isdigit():continue
    try:
        fds=list((task/'fd').iterdir())
        for fp in fds:
            try:target=os.readlink(fp)
            except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
            assert not re.match(r'^/dev/(?:video\d+|media\d+|v4l-subdev\d+|dma_heap/[^/]+)(?:$| )',target),'Active media/DMA fd '+task.name+' '+target
    except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
'''

def replace_one(s,a,b):
    need(s.count(a)==1,'Old precheck boundary differs: '+a[:70]);return s.replace(a,b,1)
def prepare(m,tail):
    s=m.PRECHECK
    s=replace_one(s,'from pathlib import Path\n','from pathlib import Path\nKNOWN_TAIL='+repr(tail)+'\nKNOWN_MSG='+repr(KNOWN_MSG)+'\n'+CLASSIFY)
    s=replace_one(s,"k=(p/'kernel.kmsg').read_bytes()",IDLE+"\nk=(p/'kernel.kmsg').read_bytes()")
    s=replace_one(s,'last=None;seen=False','last=None;seen=False;seen_extra=set()')
    old="            assert seen,'Old endpoint absent';msg=b.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace');assert not (re.search(ns['FAULT'],msg,re.I) and not re.search(ns['BENIGN'],msg)) and not re.search(sys.argv[4],msg,re.I),'New fault '+str(n)+' '+msg"
    new="""            assert seen,'Old endpoint absent'
            if recovery_record(b,n):
                seen_extra.add(n);print('HISTORICAL_REBOOT_ONLY '+b.decode(errors='replace').rstrip(),flush=True)
                continue
            msg=b.split(b';',1)[1].split(b'\\n',1)[0].decode(errors='replace');assert not (re.search(ns['FAULT'],msg,re.I) and not re.search(ns['BENIGN'],msg)) and not re.search(sys.argv[4],msg,re.I),'New fault '+str(n)+' '+msg"""
    s=replace_one(s,old,new)
    s=replace_one(s,"    assert seen,'Old endpoint absent'\nfinally", "    assert seen and seen_extra==set(range(2655,2662)),'Historical teardown incomplete'\nfinally")
    compile(s,'reboot-only precheck','exec');return s

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run')
    tail=evidence(P);m=types.ModuleType('fresh_recovery');p=P/OLD;m.__file__=str(p);exec(compile(checked(p,OLD_SHA),str(p),'exec'),m.__dict__)
    m.PRECHECK=prepare(m,tail)
    return m.main()
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

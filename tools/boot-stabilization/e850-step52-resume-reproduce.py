#!/usr/bin/env python3
"""Reproduce STEP52 resume from the verified previous controller; host file only."""
import hashlib
from pathlib import Path
import sys

OLD = "c42c28a1fb01f259467808435cae9cecdfbbc9431d30f1d48feb6851b7915a32"
NEW = "5793a541ec621ebfa034e9a9d7b412a60fa1736a8bd866542a3b0069c0b72bd7"

def make(raw):
    if hashlib.sha256(raw).hexdigest() != OLD:
        raise RuntimeError("Original controller SHA256 mismatch")
    s = raw.decode("utf-8")
    def once(a,b):
        nonlocal s
        if s.count(a)!=1: raise RuntimeError("Source anchor mismatch: "+a[:80])
        s=s.replace(a,b,1)
    i=s.index("def installed(a,mh):")
    j=s.index("def ps_shell",i)
    s=s[:i]+INSTALL+s[j:]
    once("{Write-Output $s;throw 'Target query failed'}","{Write-Host $s;throw 'Target query failed'}")
    once("def session(result,log,mh):","def session(result,log,mh,mf):")
    once("OV5647 connected; authorize guarded one-time trials","OV5647 connected; resume already installed trial, authorize guarded one-time trials")
    i=s.index("    start=input('Board currently powered OFF")
    j=s.index("    # RAM-first core test",i)
    s=s[:i]+RESUME+s[j:]
    once("try:session(result,log,mh)","try:session(result,log,mh,mf)")
    once("STEP52: one guarded Friday session using the already built STEP51 kit.\\nNo build.".replace("\\n","\n"),"STEP52 resume: verify the already installed STEP51 kit, then guarded trials.\\nNo build or reinstall.".replace("\\n","\n"))
    raw=s.encode("utf-8")
    if hashlib.sha256(raw).hexdigest()!=NEW: raise RuntimeError("Reproduced controller SHA256 mismatch")
    compile(s,"step52-resume","exec")
    return raw

INSTALL = r'''def installed(a,mf,mh):
    # The STEP51 receiver extracts manifest MEMBERS, not manifest.json itself.
    # Verify the existing installation against the already validated host manifest.
    # Never repair, reinstall or create files on the board in this check.
    need(mf and all(safe_name(n) and n!='manifest.json' for n in mf),'Invalid host manifest')
    expected_dirs={'.'}
    for n in mf:
        expected_dirs.update(str(q) for q in PurePosixPath(n).parents)
    q="test -d "+DEST+" && test ! -L "+DEST+" && find -P "+DEST+" -printf 'KIT_ENTRY %y %s %P\\n'"
    t=query(a,q,45)
    rows=re.findall(r'(?m)^KIT_ENTRY ([a-z]) ([0-9]+) ([^\r\n]*)$',t)
    actual={n or '.':(kind,int(size)) for kind,size,n in rows}
    need(rows and len(actual)==len(rows),'Invalid/duplicate installed inventory')
    dirs={n for n,(kind,_) in actual.items() if kind=='d'}
    files={n:size for n,(kind,size) in actual.items() if kind=='f'}
    need(len(dirs)+len(files)==len(actual),'Unexpected installed entry type (symlink/device/etc.)')
    need(dirs==expected_dirs,'Installed directory mismatch: '+str(sorted(dirs^expected_dirs)))
    expected={n:v[0] for n,v in mf.items()}
    if 'manifest.json' in files:
        need(0<files['manifest.json']<=1000000,'Unexpected manifest size')
        expected['manifest.json']=files['manifest.json']
    need(files==expected,'Installed file paths/sizes differ: '+str(sorted(n for n in set(files)|set(expected) if files.get(n)!=expected.get(n))))
    t=query(a,"find -P "+DEST+" -type f -exec sha256sum -- {} +",120)
    pairs=re.findall(r'(?m)^([0-9a-f]{64})  '+re.escape(DEST)+r'/([^\r\n]+)$',t)
    hashes={n:h for h,n in pairs}
    want={n:v[1] for n,v in mf.items()}
    if 'manifest.json' in files:want['manifest.json']=mh
    need(len(pairs)==len(hashes) and hashes==want,'Installed file SHA256 mismatch: '+str(sorted(n for n in set(hashes)|set(want) if hashes.get(n)!=want.get(n))))
    a.note('INSTALLED_KIT_HASH_PASS; '+str(len(mf))+' files verified directly; no reinstall; manifest.json '+('present and checked' if 'manifest.json' in files else 'not stored by receiver (expected)'))
    return True


'''
RESUME = '''    # Resume only the known completed installation. No restore/reinstall path.
    state(a,d,saved,'saved')
    need(installed(a,mf,mh),'Existing trial installation not verified; no reinstall')
'''

if __name__=="__main__":
    if len(sys.argv)!=3: raise SystemExit("Usage: reproduce.py OLD.py NEW.py")
    out=make(Path(sys.argv[1]).read_bytes())
    with Path(sys.argv[2]).open("xb") as f:f.write(out)
    print("REPRODUCED_SHA256_PASS "+NEW)

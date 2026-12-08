#!/usr/bin/env python3
"""Resume STEP35 from existing worktree, verifying actual source equivalence."""
import hashlib, importlib.util, os, re, stat, subprocess, sys, time
from pathlib import Path
P=Path('/mnt/c/Users/Public')


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def git(g,src,*args):
    return g.run('git','-C',src,*args,timeout=300)


def diff(g,src):
    return git(g,src,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')


def changes(g,src):
    raw=git(g,src,'diff','--no-ext-diff','--no-textconv','--no-renames','--name-status','-z','HEAD','--')
    fields=raw.split(b'\0')[:-1] if raw else []
    need(len(fields)%2==0,'Unexpected Git name-status format')
    result={os.fsdecode(p):s.decode('ascii') for s,p in zip(fields[::2],fields[1::2])}
    need(len(result)*2==len(fields) and all(s in ('A','M','D','T') for s in result.values()),'Unmerged or unsupported source change')
    return result


def identity(p):
    try: m=p.lstat().st_mode
    except FileNotFoundError:return ('absent',)
    if stat.S_ISLNK(m):return ('symlink',os.fsencode(os.readlink(p)))
    need(stat.S_ISREG(m),'Unsupported source file type: '+str(p))
    with p.open('rb') as f: return ('file',bool(m&stat.S_IXUSR),hashlib.file_digest(f,'sha256').hexdigest())


def verify_sources(g,original,src):
    need(git(g,original,'rev-parse','HEAD')==git(g,src,'rev-parse','HEAD'),'Different source base commit')
    expected=changes(g,original); before=changes(g,src)
    additions={p for p,s in expected.items() if s=='A'}
    extra={os.fsdecode(x) for x in git(g,src,'ls-files','--others','--exclude-standard','-z').split(b'\0') if x}
    need(extra<=additions,'Unexpected untracked candidate paths: '+repr(sorted(extra-additions)[:20]))
    need(all(identity(original/p)==identity(src/p) for p in additions),'Added file absent or different in restored tree')
    # Git apply does not add newly created paths to the index. Register only
    # the additions already proven identical, including ignored-but-tracked additions.
    missing=sorted(additions-set(before))
    for p in missing:git(g,src,'add','-N','-f','--',p)
    g.note('EXPECTED_ADDITIONS='+str(len(additions))+' RESTORED_DIFF_ADDITIONS_REGISTERED='+str(len(missing)))
    actual=changes(g,src)
    if actual!=expected:
        bad=sorted(p for p in expected.keys()|actual.keys() if expected.get(p)!=actual.get(p))
        raise RuntimeError('Changed path/status mismatch: '+repr([(p,expected.get(p),actual.get(p)) for p in bad[:20]]))
    bad=[p for p in expected if identity(original/p)!=identity(src/p)]
    need(not bad,'Actual changed file content/mode mismatch: '+repr(bad[:20]))
    # Canonical full-index diff is a second independent check of the tracked delta.
    opts=('diff','--no-ext-diff','--no-textconv','--no-renames','--full-index','--binary','--diff-algorithm=myers','--no-indent-heuristic','HEAD','--')
    need(git(g,original,*opts)==git(g,src,*opts),'Canonical source delta mismatch; refusing build')
    g.note('SOURCE_CONTENT_AND_CANONICAL_DIFF_PASS '+str(len(expected))+' changed paths')
    return expected


def main():
    need(os.geteuid()!=0,'Run ordinary WSL user, no sudo')
    helper=P/'e850-r3-build.py'
    need(hashlib.sha256(helper.read_bytes()).hexdigest()=='1ecb3ecc66c63fa310c7060aff22cb0824f921c536df14b44f6a74ded46034a3','Original builder identity mismatch')
    spec=importlib.util.spec_from_file_location('r3_builder',helper);g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    lp=P/('e850-r3-resume-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with lp.open('x',encoding='utf-8') as g.LOG:
        try:
            g.note('LOG: '+str(lp))
            w=g.B/'r3-regdb-6eyv3jp4';src=w/'vendor-src';out=w/'build';g.note('RESUME_DIR='+str(w))
            need(src.is_dir() and out.is_dir() and not any(out.iterdir()),'Expected unbuilt candidate directory not found; do not rerun original')
            need(src.resolve()!=g.S.resolve() and git(g,src,'rev-parse','--show-toplevel').decode().strip()==str(src.resolve()),'Wrong candidate worktree')
            hashes={'.config':'74c0572ed8ea2441f40ab51af623c1b212bd9372181c536c548bf7dbcbc5df17','arch/arm64/boot/Image':'338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b','source.diff':'ae6a30c05fa7a73c0c64b96612e6d9b870c244985457ff5dd4b896d785a1006e'}
            for n,h in hashes.items():need(g.digest(g.K/n)==h,'r2 artifact changed: '+n)
            snap=(g.K/'source.diff').read_bytes();need(diff(g,g.S)==snap and git(g,g.S,'rev-parse','HEAD').decode().strip()==g.BASE,'Original source changed')
            need(not git(g,g.S,'ls-files','--others','--exclude-standard').strip(),'Unexpected original untracked sources')
            g.note('ORIGINAL_SOURCE_PASS; reusing existing worktree')
            verify_sources(g,g.S,src)
            cert=(w/'wens.hex').read_bytes();need(hashlib.sha1(b'blob '+str(len(cert)).encode()+b'\0'+cert).hexdigest()==g.CERT_BLOB,'Pinned official certificate mismatch')
            der=bytes(int(x,16) for x in re.findall(rb'0x([0-9a-fA-F]{2})\b',cert))
            need(g.sha(der)=='eeb049594eb3a83e50bfb6782e7fdf9e96fbd5c2954a0bbb0931cd55321d0bcf' and (w/'wens.der').read_bytes()==der,'Certificate DER mismatch')
            pem=w/'wens.pem';need(g.run('openssl','x509','-in',pem,'-outform','DER')==der,'Certificate PEM mismatch')
            for n,h in [('regulatory.db','2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b'),('regulatory.db.p7s','c941c08f51c93e46722293b85631604c3740d86c3de0c75f79aef50d2e919179')]:need(g.digest(w/n)==h,'Firmware changed: '+n)
            need(g.run('openssl','cms','-verify','-binary','-inform','DER','-in',w/'regulatory.db.p7s','-content',w/'regulatory.db','-certfile',pem,'-nointern','-noverify')==(w/'regulatory.db').read_bytes(),'Signature mismatch')
            g.note('REGDB_SIGNER_AND_SIGNATURE_PASS; existing verified files reused')
            old=P/'e850-kernel-cleanup.py';need(g.digest(old)=='71b315ea7a31e8d3885171dad181ef4d8397e7a2f0db11fc9c7ca07f2e4a8c32','Build recipe changed')
            build=g.recipe(old.read_text());g.run('bash','-n','-c',build)
            need(os.statvfs(g.B).f_bavail*os.statvfs(g.B).f_frsize>=16*1024**3,'Need 16 GiB free for build')
            need(input('Verified restored source. Resume isolated r3 build only. Type BUILD-R3: ')=='BUILD-R3','Not approved')
            cp=src/'net/wireless/certs/wens.hex';need(not cp.exists(),'Candidate certificate already present');cp.write_bytes(cert);git(g,src,'add','-N','--','net/wireless/certs/wens.hex')
            combined=diff(g,src);(w/'combined.diff').write_bytes(combined);g.note('R3_SOURCE_DIFF_SHA256='+g.sha(combined))
            bp=out/'build-r3.sh';bp.write_text(build);g.note('BUILD_DIR='+str(out))
            with (out/'build.log').open('w',encoding='utf-8') as f:
                with subprocess.Popen(['bash',str(bp),str(out)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',bufsize=1) as p:
                    for i,line in enumerate(p.stdout,1):
                        f.write(line);f.flush()
                        if i%200==0:print('BUILD:',line.rstrip(),flush=True)
                    rc=p.wait()
            lines=(out/'build.log').read_text(errors='replace').splitlines();g.note('\n'.join(lines[-35:]))
            need(rc==0 and 'R3_CANDIDATE_HOST_PASS' in lines,'Host build failed; full build.log retained')
            need(der in (out/'arch/arm64/boot/Image').read_bytes(),'New certificate missing from Image')
            for n,h in hashes.items():need(g.digest(g.K/n)==h,'Original r2 artifact changed: '+n)
            need(diff(g,g.S)==snap and diff(g,src)==combined,'Source changed during build')
            for n in ('config.diff','SHA256SUMS','kernel.release'):g.note((out/n).read_text())
            g.note('STEP35_R3_HOST_PASS; no board changes or reboot')
        except (Exception,KeyboardInterrupt) as e:g.note('STOP: '+str(e));return 1
        finally:g.note('UPLOAD ONLY: '+str(lp))
    return 0
if __name__=='__main__':sys.exit(main())

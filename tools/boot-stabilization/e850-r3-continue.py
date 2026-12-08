#!/usr/bin/env python3
"""Resume existing verified STEP35 worktree after NEW initialization error."""
import collections, hashlib, importlib.util, os, re, subprocess, sys, time
from pathlib import Path
P=Path('/mnt/c/Users/Public')
DIFF='60e109c8ccca02c72cb65f8e02d8d66b3b9d5a4f8333e0fe08a67b105e482a10'


def need(ok,msg):
    if not ok: raise RuntimeError(msg)


def corrected_recipe(old):
    lines=old.splitlines(keepends=True)
    need(lines.count('NEW="$1"\n')==1 and lines.count('SRC="$NEW/../vendor-src"\n')==1,'Unexpected original recipe')
    lines.remove('NEW="$1"\n')
    i=lines.index('SRC="$NEW/../vendor-src"\n')
    lines[i:i+1]=['NEW="$(realpath -e -- "$1")"\n','SRC="$(cd "$NEW/../vendor-src" && pwd -P)"\n']
    lines.insert(2,"trap 'r=$?; echo \"BUILD_ERROR line=$LINENO rc=$r command=$BASH_COMMAND\" >&2' ERR\n")
    return ''.join(lines)


def main():
    need(os.geteuid()!=0,'Run ordinary WSL user, no sudo')
    p=P/'e850-r3-build.py'
    need(hashlib.sha256(p.read_bytes()).hexdigest()=='1ecb3ecc66c63fa310c7060aff22cb0824f921c536df14b44f6a74ded46034a3','Original builder changed')
    spec=importlib.util.spec_from_file_location('builder',p);g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    lp=P/('e850-r3-continue-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex()+'.log')
    with lp.open('x',encoding='utf-8') as g.LOG:
        try:
            g.note('LOG: '+str(lp))
            w=g.B/'r3-regdb-6eyv3jp4';src=w/'vendor-src';out=w/'build'
            need(set(x.name for x in out.iterdir())=={'build-r3.sh','build.log'},'Unexpected build outputs; stop without overwriting')
            need('NEW: unbound variable' in (out/'build.log').read_text(),'Unexpected previous failure')
            hashes={'.config':'74c0572ed8ea2441f40ab51af623c1b212bd9372181c536c548bf7dbcbc5df17','arch/arm64/boot/Image':'338e63c77022f30cb3d5ea4edfe8d40ec47db50011c534a0d2051f71dbf4003b','source.diff':'ae6a30c05fa7a73c0c64b96612e6d9b870c244985457ff5dd4b896d785a1006e'}
            def check():
                for n,h in hashes.items():need(g.digest(g.K/n)==h,'Original r2 changed: '+n)
                for tree,expected in ((g.S,(g.K/'source.diff').read_bytes()),(src,(w/'combined.diff').read_bytes())):
                    need(g.run('git','-C',tree,'rev-parse','HEAD').decode().strip()==g.BASE,'Source HEAD changed')
                    need(g.run('git','-C',tree,'diff','--no-ext-diff','--no-textconv','--binary','HEAD')==expected,'Source delta changed: '+str(tree))
                    need(not g.run('git','-C',tree,'ls-files','--others','--exclude-standard').strip(),'Unexpected untracked sources')
                need(g.digest(w/'combined.diff')==DIFF,'Combined source snapshot mismatch')
            check()
            cert=(src/'net/wireless/certs/wens.hex').read_bytes()
            need(hashlib.sha1(b'blob '+str(len(cert)).encode()+b'\0'+cert).hexdigest()==g.CERT_BLOB,'Official certificate changed')
            der=bytes(int(x,16) for x in re.findall(rb'0x([0-9a-fA-F]{2})\b',cert))
            need(g.sha(der)=='eeb049594eb3a83e50bfb6782e7fdf9e96fbd5c2954a0bbb0931cd55321d0bcf' and g.run('openssl','x509','-in',w/'wens.pem','-outform','DER')==der,'Certificate mismatch')
            for n,h in [('regulatory.db','2fb33ca0074db573e05ef7dd50bb45b63c0ff98b7e852e1105ebad536fae8e6b'),('regulatory.db.p7s','c941c08f51c93e46722293b85631604c3740d86c3de0c75f79aef50d2e919179')]:need(g.digest(w/n)==h,'Firmware changed: '+n)
            need(g.run('openssl','cms','-verify','-binary','-inform','DER','-in',w/'regulatory.db.p7s','-content',w/'regulatory.db','-certfile',w/'wens.pem','-nointern','-noverify')==(w/'regulatory.db').read_bytes(),'Signature mismatch')
            template=P/'e850-kernel-cleanup.py';need(g.digest(template)=='71b315ea7a31e8d3885171dad181ef4d8397e7a2f0db11fc9c7ca07f2e4a8c32','Builder template changed')
            old=g.recipe(template.read_text());need((out/'build-r3.sh').read_text()==old,'Previous recipe differs')
            build=corrected_recipe(old);g.run('bash','-n','-c',build)
            # Execute the real corrected preflight, under set -u, before copying config or compiling.
            head,sep,_=build.partition('cp "$OLD/.config" "$NEW/.config"\n');need(sep,'Preflight boundary missing')
            g.run('bash','-c',head+'printf "%s\\n" "$NEW" "$SRC" "$SNAP"\n','preflight',out)
            g.note('SOURCE_SIGNATURE_AND_EXECUTED_SHELL_PREFLIGHT_PASS')
            need(input('Continue existing r3 host build only. Type BUILD-R3: ')=='BUILD-R3','Not approved')
            bp=out/'build-r3-fixed.sh';bp.write_text(build);g.note('BUILD_DIR='+str(out))
            tail=collections.deque(maxlen=80)
            with (out/'build-fixed.log').open('x',encoding='utf-8') as f:
                with subprocess.Popen(['bash',str(bp),str(out)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',bufsize=1) as proc:
                    for i,line in enumerate(proc.stdout,1):
                        f.write(line);f.flush();tail.append(line)
                        if i%200==0 or 'BUILD_ERROR' in line:print('BUILD:',line.rstrip(),flush=True)
                    rc=proc.wait()
            g.note(''.join(tail));need(rc==0 and 'R3_CANDIDATE_HOST_PASS\n' in tail,'Host build failed; build-fixed.log retained')
            need(der in (out/'arch/arm64/boot/Image').read_bytes(),'Certificate missing from Image');check()
            for n in ('config.diff','SHA256SUMS','kernel.release'):g.note((out/n).read_text())
            g.note('STEP35_R3_HOST_PASS; no board changes or reboot')
        except (Exception,KeyboardInterrupt) as e:g.note('STOP: '+str(e));return 1
        finally:g.note('UPLOAD ONLY: '+str(lp))
    return 0
if __name__=='__main__':sys.exit(main())

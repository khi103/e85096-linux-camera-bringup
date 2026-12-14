#!/usr/bin/env python3
"""Prepare an exact reference WLAN DB candidate, host only; never change RF policy."""
import hashlib, json, os, re, struct, subprocess, sys, time, zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public'); HOME=Path.home()/'soc-project'
EVIDENCE='e850-wlan-regulatory-20261214-153117-c8f27e.zip'
EVIDENCE_SHA='a20965b2077aa2e2c32612f47ee946d8c13695aee9660d95f540b5a9b6bc97fe'
GUI='e850-gui-idle-resume-20261214-213829-97231e.zip'
GUI_SHA='a1c934fff1f49080dad3909b765357fb19d93879a6ee6cacbfb5e85025a1cb20'
REF='ff875bb8fa31bfece6f6b1e937374761fea31170'
SRC='drivers/net/wireless/scsc/reg_info.c'; SRC_SHA='76c6135b03a1d4b819ef10563fddafe1d611de323ef4ca98e7de4eddedda892f'
DB_SHA='98dbbb5f60eba916be85955c69a0fe9a755e9532184bad78e4b9d566a74b9f58'

def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,digest,cap):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=cap,'Missing/unsafe '+str(p))
    b=p.read_bytes();need(sha(b)==digest,'Identity differs '+p.name);return b

def parse(data,modern):
    need(8<=len(data)<=2*1024*1024,'DB extent');off=0
    def take(n):
        nonlocal off
        need(0<=n<=len(data)-off,'Truncated DB');v=data[off:off+n];off+=n;return v
    def u():return struct.unpack('<I',take(4))[0]
    version=u();major=minor=None
    if modern:major,minor=u(),u()
    start=off;nf=u();need(0<nf<=4096 and nf<=(len(data)-off)//12,'Range count')
    ranges=[(u(),u(),u()) for _ in range(nf)]
    need(all(0<a<b<=100000 and 0<c<=100000 for a,b,c in ranges),'Range values')
    nr=u();need(0<nr<=4096 and nr<=(len(data)-off)//12,'Rule count')
    rules=[(u(),u(),u()) for _ in range(nr)];need(all(i<nf for i,_,_ in rules),'Rule index')
    nc=u();need(0<nc<=4096 and nc<=(len(data)-off)//4,'Collection count')
    groups=[]
    for _ in range(nc):
        n=u();need(0<n<=12,'Collection extent');v=[u() for _ in range(n)];need(all(i<nr for i in v),'Collection index');groups.append(v)
    nn=u();need(0<nn<=1024 and nn<=(len(data)-off)//8,'Country count')
    countries=[]
    for _ in range(nn):
        raw=take(4);i=u();need(i<nc,'Country index');countries.append((raw[:2],raw[2],raw[3],i))
    need(off==len(data) and any(c[0]==b'KR' for c in countries),'DB end/KR missing')
    return {'script_version':version,'major':major,'minor':minor,'counts':[nf,nr,nc,nn],'payload_sha256':sha(data[start:]),'payload':data[start:]}

def classify(data,old):
    m=parse(data,True)
    need(m['script_version']==old['script_version'],'Script version differs')
    need(m['payload']==old['payload'],'Regulatory payload differs; no automatic candidate')
    return {k:v for k,v in m.items() if k!='payload'}

def git(repo,*args,timeout=8):
    # Local object access only. No checkout, fetch, clean, or working-tree changes.
    p=subprocess.run(['git','-C',str(repo),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0'))
    return p.stdout if p.returncode==0 else None

def repos(home):
    need(home.is_dir(),'soc-project missing');found=[]
    for p in sorted(home.iterdir()):
        if p.is_dir() and not p.is_symlink() and (p/'.git').exists():found.append(p)
    need(len(found)<=40,'Unexpected repository count; no broad search')
    return found

def read_prior():
    checked(P/GUI,GUI_SHA,10000)
    with zipfile.ZipFile(P/GUI) as z:
        need(z.testzip() is None,'GUI CRC');j=json.loads(z.read('summary.json'));need(j['status']=='PASS' and j['target']['network-result.json']['installed']==135,'GUI evidence differs')
    checked(P/EVIDENCE,EVIDENCE_SHA,200000)
    with zipfile.ZipFile(P/EVIDENCE) as z:
        need(z.testzip() is None,'Regulatory CRC');b=z.read('slsi_reg_database.bin');s=z.read('source/'+SRC)
    need(sha(b)==DB_SHA and sha(s)==SRC_SHA,'Exact source/DB differs');return b

def main():
    need(os.geteuid()!=0 and sys.argv[1:]==['--run'],'Ordinary WSL user --run');start=time.monotonic();out=P/('e850-wlan-regdb-match-'+time.strftime('%Y%m%d-%H%M%S')+'-'+os.urandom(3).hex());out.mkdir();report={'status':'STOP','scope':'HOST_ONLY_NO_RF_OR_BOARD_CHANGE','reference_matches':[],'parser_history':[],'candidates':[]};rc=1
    try:
        b=read_prior();old=parse(b,False);report['old_db']={k:v for k,v in old.items() if k!='payload'};need(old['counts']==[55,118,109,252],'Historical DB counts differ')
        root=HOME/'linux510-vendor';need(checked(root/SRC,SRC_SHA,100000),'Local parser differs')
        head=git(root,'rev-parse','HEAD');need(head is not None,'Local Git HEAD unavailable');report['kernel_head']=head.decode().strip()
        print('REGDB_MISMATCH_CONFIRMED',flush=True)
        # Check only the pinned reference commit, never arbitrary downloaded DBs.
        for r in repos(HOME):
            commit=git(r,'rev-parse','--verify',REF+'^{commit}')
            if commit is None or commit.decode().strip()!=REF:continue
            tree=git(r,'ls-tree','-r','--name-only',REF,timeout=15);need(tree is not None and len(tree)<=32*1024*1024,'Reference tree unavailable/bound')
            paths=[x for x in tree.decode().splitlines() if x.endswith('/slsi_reg_database.bin') or x=='slsi_reg_database.bin'];need(len(paths)<=16,'Unexpected reference DB count')
            report['reference_matches'].append({'repo':r.name,'commit':REF,'paths':paths})
            for name in paths:
                data=git(r,'show',REF+':'+name);need(data is not None and 0<len(data)<=2*1024*1024,'Reference DB unavailable/bound')
                row={'repo':r.name,'commit':REF,'path':name,'size':len(data),'sha256':sha(data)}
                try:
                    row.update(classify(data,old));dest=out/('reference-'+sha(data)[:16]+'.bin')
                    if not dest.exists():dest.write_bytes(data)
                    need(dest.read_bytes()==data,'Candidate readback');row['status']='EXACT_PAYLOAD_MATCH_NOT_FOR_INSTALL';row['local_file']=dest.name
                except RuntimeError as ex:row['status']='REJECTED';row['reason']=str(ex)
                report['candidates'].append(row)
        # Narrow history check for a genuine old-layout parser, not a fabricated version.
        history=git(root,'log','--all','-n','12','--format=%H','--',SRC,timeout=12)
        if history:
            for commit in history.decode().splitlines():
                if not re.fullmatch(r'[0-9a-f]{40}',commit):continue
                s=git(root,'show',commit+':'+SRC)
                if s is None or len(s)>100000:continue
                a=s.find(b'&script_version');f=s.find(b'&num_freqbands',a+1)
                if a<0 or f<0:continue
                row={'commit':commit,'sha256':sha(s),'has_major_minor_read':b'db_major_version' in s[a:f] or b'db_minor_version' in s[a:f]}
                report['parser_history'].append(row)
        matched=any(v['status']=='EXACT_PAYLOAD_MATCH_NOT_FOR_INSTALL' for v in report['candidates'])
        report['status']='REFERENCE_CANDIDATE_READY_HOST_ONLY' if matched else 'BLOCKED_NO_VERIFIED_MATCHING_REFERENCE_DB'
        print(report['status'],flush=True);rc=0 if matched else 1
    except (Exception,KeyboardInterrupt) as ex:report['error']=str(ex);print('STOP:',ex,flush=True)
    report['total_seconds']=round(time.monotonic()-start,2);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    dst=out.with_suffix('.zip')
    with zipfile.ZipFile(dst,'x',zipfile.ZIP_DEFLATED) as z:z.write(out/'summary.json','summary.json')
    with zipfile.ZipFile(dst) as z:need(z.testzip() is None,'Result CRC')
    print('UPLOAD:',dst,'; keep candidates locally, do not install',flush=True);return rc
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

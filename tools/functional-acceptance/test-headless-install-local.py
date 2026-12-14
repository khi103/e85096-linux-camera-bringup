#!/usr/bin/env python3
"""Local source/manifest replay and PTY transfer tests; no board or Windows I/O."""
import base64,gzip,hashlib,importlib.util,json,os,pathlib,pty,re,select,shutil,tarfile,tempfile,termios,time,zipfile
ROOT=pathlib.Path('/mnt/data')
s=importlib.util.spec_from_file_location('install',ROOT/'e850-headless-install.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
c=m.load_color(ROOT);raw,k=c.prior(ROOT);z=zipfile.ZipFile(ROOT/m.PRIOR);assert z.testzip() is None and m.sha(z.read('kernel.kmsg'))==m.PREFIX[1]
files={x['name']:[x['bytes'],x['sha256']] for x in json.loads(z.read('packages.json'))['packages']};assert len(files)==133 and sum(v[0] for v in files.values())==86357324
for install in (False,True):
    src=m.build(c,raw,files,[86446080,'0'*64],'/run/e850-headless-install-20261214-180000-abc123-rx',install);assert len(gzip.compress(src,mtime=0))<65536;compile(src,'worker','exec')
print('ACTUAL_ARCHIVE_AND_BOTH_TARGET_COMPILE_PASS')
ns={'re':re,'need':m.need};exec(m.INSTALL,ns);fn=ns['apt_plan'];fn('Inst a (1 local [arm64])\nInst b (2 local [all])\n',{'a':'1','b':'2'})
for bad in ['Inst a [0] (1 local [arm64])\nInst b (2 local [all])\n','Inst a (1 local [arm64])\n','Inst a (1 local [arm64])\nInst b (2 local [all])\nRemv c [1]\n']:
    try:fn(bad,{'a':'1','b':'2'})
    except RuntimeError:pass
    else:raise AssertionError('bad plan accepted')
print('APT_PLAN_POSITIVE_AND_3_NEGATIVE_PASS')
with tempfile.TemporaryDirectory() as d:
    d=pathlib.Path(d);f=d/'pkgs';f.mkdir();(f/'a.deb').write_bytes(bytes(range(256))*1000);(f/'b.deb').write_bytes(b'xyz');mf={x.name:m.ident(x) for x in f.iterdir()};b=d/'packages.tar';bid=m.bundle(f,mf,b);data=b.read_bytes()
    for negative in (False,True):
        stage=d/('bad' if negative else 'ok');stage.mkdir();master,slave=pty.openpty();old=termios.tcgetattr(slave)
        pid=os.fork()
        if pid==0:
            os.close(master);os.dup2(slave,0);os.dup2(slave,1);os.dup2(slave,2);os.close(slave)
            # Simulate the exact device/boot prerequisites, but use a real PTY for bytes.
            os.ttyname=lambda _: '/dev/ttyGS0'
            ns=dict(P=pathlib.Path,need=m.need,ident=lambda p:[0,m.STATUS_SHA] if str(p)=='/var/lib/dpkg/status' else m.ident(pathlib.Path(p)),shutil=shutil,os=os,time=time,hashlib=hashlib,STAGE=stage,BUNDLE=bid,PKGS=mf,BLOCK=m.BLOCK,STATUS_SHA=m.STATUS_SHA,BOOT=m.BOOT,guard=lambda mon:None,check_services=lambda:None,roles=lambda:{'state':'b_peripheral','id':'1'},read=lambda _: 'configured',UDC='mock',bound=lambda:[],state=lambda:None,env_after=lambda:None,filejson=lambda n,v:(stage/n).write_text(json.dumps(v)))
            exec(m.TRANSFER,ns)
            try:ns['receive'](None)
            except Exception as e:print('EXPECTED_STOP '+str(e),flush=True);os._exit(1)
            os._exit(0)
        def read_until(mark):
            x=b'';end=time.monotonic()+5
            while time.monotonic()<end:
                if select.select([master],[],[],.1)[0]:x+=os.read(master,65536)
                if mark in x:return x
            raise AssertionError(('timeout',mark,x[-1000:]))
        read_until(b'PACKAGE_RX_READY')
        for off in range(0,len(data),m.BLOCK):
            block=data[off:off+m.BLOCK];digest=m.sha(block) if not negative else '0'*64;line=f'E850_P {off} {digest} '.encode()+base64.b64encode(block)+b'\n'
            while line:n=os.write(master,line);line=line[n:]
            if negative:read_until(b'EXPECTED_STOP');break
            ack=read_until(('PACKAGE_ACK '+str(off+len(block))).encode())
        if not negative and b'PACKAGE_RX_DONE' not in ack:read_until(b'PACKAGE_RX_DONE')
        _,status=os.waitpid(pid,0);assert os.waitstatus_to_exitcode(status)==int(negative);assert termios.tcgetattr(slave)==old
        if not negative:assert (stage/'debs/a.deb').read_bytes()==(f/'a.deb').read_bytes()
        else:assert not (stage/'debs').exists()
        os.close(master);os.close(slave)
    print('PTY_MULTIBLOCK_TRANSFER_AND_BAD_HASH_REJECT_TERMIOS_RESTORE_PASS')
    # Actual unpack code rejects an unexpected member or digest mismatch.
    ns=dict(P=pathlib.Path,need=m.need,ident=m.ident,shutil=shutil);exec(m.TRANSFER,ns)
    for i,bad in enumerate(({'a.deb':mf['a.deb']},{**mf,'b.deb':[3,'0'*64]})):
        try:ns['unpack'](b,d/('unpack-bad'+str(i)),bad)
        except RuntimeError:pass
        else:raise AssertionError('bad manifest accepted')
print('ALL_LOCAL_TESTS_PASS; Windows PowerShell and board NOT_RUN')

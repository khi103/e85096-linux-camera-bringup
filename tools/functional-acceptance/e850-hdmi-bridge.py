#!/usr/bin/env python3
"""Guarded one-time volatile LT8912B programming + detached HDMI test.
Uses the exact operator-recovered reference privately; never executes its shell.
Reuses the previously successful ACM detach/restore controller unchanged except
for verified source anchors, new bridge phase and latest evidence prefix.
"""
import hashlib,io,json,re,sys,types,zipfile
from pathlib import Path
P=Path('/mnt/c/Users/Public')
OFF='e850-hdmi-offline.py'; OFF_SHA='1054b5dce09918921f5c2cc3cc4ef9bfa288164cb673b63eae80ddaa88bff94a'
REF='e850-hdmi-reference-1etEKy.txt'; REF_SHA='01ce150263b80b6b4f4dfb66ddf32b5c7f1f37e3a39e3b86cb0337577acbecd7'
PRIOR='e850-hdmi-offline-20261214-110615-12957f.zip'; PRIOR_SHA='c20ac4952b1a96c115dce42e280d6edaa83e4214c4e8833444d3a0d5e0f5cf32'
KMSG_SHA='b9a68cd9d01878b7e7b521c71c9c214bb5239ed80d0ecb5f419a3ec5043456a8'
BOOT='0f17b843-7f51-4f84-aedb-c75ae26c0988'; ENV_SHA='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'

def need(v,msg):
    if not v:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,n):
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==n,'Missing/unsafe/size differs '+str(p));b=p.read_bytes();need(sha(b)==h,'Hash differs '+str(p));return b
def once(s,a,b):
    need(s.count(a)==1,'Exact source anchor differs: '+a[:85]);return s.replace(a,b,1)

def parse_reference(raw):
    need(len(raw)==3538 and sha(raw)==REF_SHA,'Reference identity differs; no register writes')
    text=raw.decode('ascii');start='# lt8912_write_init_config:';end='hpd=$(( $(r $MAIN 0xc1) & 0x80 ))'
    need(text.count(start)==1,'Reference sequence start differs')
    seq=text.split(start,1)[1];need(seq.count(end)==1,'Reference sequence end differs');seq=seq.split(end,1)[0];seq=seq.split('\n',1)[1].replace('\\\n',' ')
    ops=[];pages={'$MAIN':0x48,'$DSI':0x49}
    def byte(s):
        need(re.fullmatch(r'0x[0-9a-fA-F]{2}',s) is not None,'Unexpected register/value');return int(s,16)
    for line in seq.splitlines():
        line=line.strip()
        if not line or line.startswith('#'):continue
        t=line.split();kind=t[0]
        if kind=='regs':
            need(len(t)>=4 and len(t)%2==0 and t[1] in pages,'Invalid register group')
            ops.extend(('write',pages[t[1]],byte(t[i]),byte(t[i+1])) for i in range(2,len(t),2))
        elif kind=='w':
            m=re.fullmatch(r'w (\$MAIN|\$DSI) (0x[0-9a-f]{2}) \$\(\( \$\(r (\$MAIN|\$DSI) (0x[0-9a-f]{2})\) \| (0x[0-9a-f]{2}) \)\)',line)
            if m:
                need(m[1]==m[3] and m[2]==m[4],'Read/modify/write target differs');ops.append(('or',pages[m[1]],byte(m[2]),byte(m[5])))
            else:
                need(len(t)==4 and t[1] in pages,'Invalid single write');ops.append(('write',pages[t[1]],byte(t[2]),byte(t[3])))
        elif line=='sleep 0.02':ops.append(('sleep',20))
        else:raise RuntimeError('Unrecognized reference operation')
    need(len(ops)==116 and sum(o[0]=='write' for o in ops)==113 and sum(o[0]=='or' for o in ops)==2 and sum(o[0]=='sleep' for o in ops)==1,'Reference operation inventory differs')
    return ops

def latest(prefix,raw):
    need(len(raw)==138860 and sha(raw)==PRIOR_SHA,'Previous detached evidence differs')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names={'boot1-env.bin','hdmi-result.json','kernel.kmsg','operator-observation.json','session.log','unit-status.txt','worker-plan.json','worker.log'}
        need(len(z.namelist())==len(names) and set(z.namelist())==names and z.testzip() is None,'Previous HDMI archive CRC/inventory')
        r=json.loads(z.read('hdmi-result.json'));need(r['operator_observation']=='NO-SIGNAL' and r['physical_hdmi']=='NOT_ESTABLISHED' and r['memory_readback']=='PASS' and r['original_sha256']==r['restored_sha256'] and r['hold_seconds']==20,'Prior result differs')
        need(r['unit_status']=={'ActiveState':'active','SubState':'exited','Result':'success','ExecMainCode':'1','ExecMainStatus':'0'},'Previous unit status differs')
        need(json.loads(z.read('worker-plan.json'))['boot']==BOOT,'Previous boot differs')
        env=z.read('boot1-env.bin');need(len(env)==131072 and sha(env)==ENV_SHA,'Previous saved environment differs');k=z.read('kernel.kmsg')
    need(k.startswith(prefix) and len(k)==146953 and sha(k)==KMSG_SHA and [int(x) for x in re.findall(rb'(?m)^\d+,(\d+),\d+,[^;\n]+;',k)]==list(range(1833)),'Previous log prefix/range differs');return k

BRIDGE=r'''
# Exact reference operations were parsed from the SHA-pinned private source on
# the host. No forced I2C, arbitrary shell, bus scan, DT/clock/GPIO changes.
def bridge_preflight(mon):
    mon.drain();temps()
    dt=P('/sys/firmware/devicetree/base').resolve(strict=True);node=dt/'lt8912b_1080p60'
    def cells(p):
        b=p.read_bytes();need(len(b)%4==0,'Malformed DT cells '+str(p));return struct.unpack('>'+str(len(b)//4)+'I',b)
    for n,v in {'resolution':(1920,1080),'timing,refresh':(60,),'timing,h-porch':(148,88,44),'timing,v-porch':(36,4,5),'data_lane':(4,),'mode':(0,),'eotp_disabled':(1,),'dsc_en':(0,)}.items():need(cells(node/n)==v,'HDMI DT differs '+n)
    need(cells(dt/'panel_0'/'ddi_id')==(255,) and cells(dt/'panel_0'/'lcd_info')==cells(node/'phandle'),'Panel selector differs')
    need(cells(dt/'decon_f@0x13060000'/'psr_mode')==(0,),'Not DECON video mode')
    for n in ('13060000.decon_f','13070000.dsim'):need((P('/sys/bus/platform/devices')/n/'driver').is_symlink(),'Display binding absent '+n)
    adapters=[p for p in P('/sys/bus/i2c/devices').glob('i2c-*') if (p/'of_node').is_symlink() and (p/'of_node').resolve()==dt/'i2c@13840000']
    need(len(adapters)==1 and re.fullmatch(r'i2c-\d+',adapters[0].name),'Unique HDMI I2C adapter absent');bus=adapters[0].name[4:];dev=P('/dev/i2c-'+bus);st=dev.stat()
    need(dev.is_char_device() and read('/sys/class/i2c-dev/i2c-'+bus+'/dev')==str(os.major(st.st_rdev))+':'+str(os.minor(st.st_rdev)),'I2C chardev identity differs')
    for a in ('0048','0049'):need(not os.path.lexists('/sys/bus/i2c/devices/'+bus+'-'+a),'I2C client already registered; no force access')
    tools=[shutil.which(n) for n in ('i2cget','i2cset')];need(all(tools),'I2C tools missing')
    # Refuse another userspace owner before bridge access. Existing service idle
    # guard covers camera/GPU/display. Recheck after the cable swap.
    for p in P('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            for f in (p/'fd').iterdir():
                try:d=os.readlink(f)
                except FileNotFoundError:continue
                need(d!=str(dev),'HDMI I2C adapter already open')
        except (FileNotFoundError,ProcessLookupError,NotADirectoryError):continue
    fd=os.open('/dev/fb0',os.O_RDONLY|os.O_CLOEXEC|os.O_NONBLOCK)
    try:geometry(*query_fb(fd))
    finally:os.close(fd)
    mon.drain();temps();return bus,tools

def bridge_transfer(bus,tools,ops,guard):
    deadline=time.monotonic()+35;count=0;writes=0
    def access(kind,addr,reg,val=None):
        nonlocal count,writes
        guard();need(time.monotonic()<deadline,'Bridge time bound exceeded; no retry')
        need(addr in (0x48,0x49) and 0<=reg<=255 and (val is None or 0<=val<=255),'Invalid bridge access')
        args=[tools[0 if kind=='read' else 1],'-y',bus,hex(addr),hex(reg)]
        if kind=='write':args.append(hex(val))
        args.append('b')
        p=subprocess.run(args,capture_output=True,text=True,timeout=3);count+=1
        print('BRIDGE_IO',count,kind,hex(addr),hex(reg),val,'RC',p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
        need(p.returncode==0,'Bridge transaction failed; partial volatile configuration possible; no retry')
        guard()
        if kind=='read':
            need(re.fullmatch(r'0x[0-9a-fA-F]{2}',p.stdout.strip()),'Unexpected I2C read response');return int(p.stdout.strip(),16)
        writes+=1
    chip=[access('read',0x48,0),access('read',0x48,1)];need(chip==[0x12,0xb2],'LT8912B chip ID differs; no writes')
    before=bool(access('read',0x48,0xc1)&0x80)
    for op in ops:
        if op[0]=='sleep':need(op==('sleep',20),'Unexpected delay');time.sleep(.02);guard();continue
        kind,addr,reg,val=op;need(kind in ('write','or'),'Invalid bridge operation')
        if kind=='or':val|=access('read',addr,reg)
        access('write',addr,reg,val)
    need(writes==115,'Write count differs')
    # Only read back the two RMW mode bits which the reference explicitly reads.
    sync=access('read',0x48,0xab);mode=access('read',0x48,0xb2)
    need(sync&3==3 and mode&1==1,'Bridge mode bit readback differs')
    after=bool(access('read',0x48,0xc1)&0x80);guard()
    return {'chip_id':chip,'writes':writes,'transactions':count,'hpd_before':before,'hpd_after':after,'sync_bits':sync&3,'hdmi_mode_bit':mode&1,'reference_sha256':BRIDGE_REF_SHA,'volatile_programming':'PASS'}

def program_bridge(mon):
    bus,tools=bridge_preflight(mon)
    def guard():mon.drain();temps()
    r=bridge_transfer(bus,tools,BRIDGE_OPS,guard);r['bus']=int(bus)
    print('BRIDGE_RESULT '+json.dumps(r,sort_keys=True),flush=True);return r
'''

def bridge_source(ops):
    return '\nBRIDGE_OPS='+repr(ops)+'\nBRIDGE_REF_SHA='+repr(REF_SHA)+'\n'+BRIDGE

def verify_bridge(r):
    b=r.get('bridge',{});need(b.get('chip_id')==[18,178] and b.get('writes')==115 and b.get('transactions')==123 and b.get('reference_sha256')==REF_SHA and b.get('sync_bits')==3 and b.get('hdmi_mode_bit')==1 and b.get('volatile_programming')=='PASS' and type(b.get('hpd_before')) is bool and type(b.get('hpd_after')) is bool,'Bridge programming proof absent');return b

def adapted(raw,ops):
    need(len(raw)==17568 and sha(raw)==OFF_SHA,'Previous controller differs');s=raw.decode('utf-8')
    s=once(s,'WAIT=85','WAIT=150')
    s=once(s,"s=f.once(s,'    result=display(mon)','    await_swap(mon)\\n    result=display(mon)')", "s=f.once(s,'\\nstate();mon=Monitor()','\\n'+bridge_source(OPS)+'\\nstate();mon=Monitor()')\n    s=f.once(s,'    result=display(mon)','    bridge_preflight(mon)\\n    await_swap(mon)\\n    bridge=program_bridge(mon)\\n    result=display(mon)\\n    result[\"bridge\"]=bridge')")
    s=once(s,'k=h.previous(h.checked(P/h.PRIOR,h.PRIOR_SHA,4*1024*1024),expected)','k=latest(h.previous(h.checked(P/h.PRIOR,h.PRIOR_SHA,4*1024*1024),expected),checked(P/PRIOR,PRIOR_SHA,138860))')
    s=once(s,"ov.confirm('HDMI-OFFLINE','USB ACM connected, HDMI cable initially removed, independent board power, FTDI connected, Minicom closed, cooling and physical recovery available. Authorize one detached 20-second RGB test after a 45-second cable swap window; no reboot or mode change.')", "ov.confirm('HDMI-BRIDGE','USB ACM connected, HDMI initially removed, independent power, FTDI, Minicom closed, cooling and recovery available. Authorize one volatile LT8912B bridge programming sequence and 20-second RGB test after 45-second cable swap. Bridge registers remain configured until reset/power; no persistent writes, no force I2C, no DECON mode change or reboot.')")
    s=once(s,'wait at least 85 seconds','wait at least 150 seconds')
    s=once(s,'RGB bars should appear after about 45 seconds and remain for 20 seconds.','Bridge initialization starts after 45 seconds; then RGB bars remain for 20 seconds. Watch throughout the next 150 seconds.')
    s=once(s,"rj.update({'source_contract':contract", "bridge=verify_bridge(rj);rj.update({'source_contract':contract")
    s=once(s,"'PASS' if obs=='RGB' else 'NOT_ESTABLISHED'", "'PASS' if obs=='RGB' and bridge['hpd_after'] else 'NOT_ESTABLISHED'")
    need(s.count('e850-hdmi-offline-')==2,'Result naming anchors differ');s=s.replace('e850-hdmi-offline-','e850-hdmi-bridge-')
    m=types.ModuleType('hdmi_bridge_adapted');m.__file__='<verified adapted detached controller>';m.__dict__.update(OPS=ops,bridge_source=bridge_source,latest=latest,checked=checked,PRIOR=PRIOR,PRIOR_SHA=PRIOR_SHA,verify_bridge=verify_bridge);exec(compile(s,m.__file__,'exec'),m.__dict__);return m

def main():
    need(sys.argv[1:]==['--run'],'Use --run only');raw=checked(P/OFF,OFF_SHA,17568);ops=parse_reference(checked(P/REF,REF_SHA,3538));return adapted(raw,ops).main()
if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as ex:print('STOP:',ex,flush=True);sys.exit(1)

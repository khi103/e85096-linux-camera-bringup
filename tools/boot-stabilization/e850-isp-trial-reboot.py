from pathlib import Path as P
import sys,os,hashlib,time,subprocess as s,re
def need(val,why):
 if not val:raise RuntimeError(why)
def read(n):return P(n).read_text().strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def cmd(*a):return s.check_output(a,text=True,timeout=6).strip()
envsha='01b99e841cce9f25ade9f25ea70329cb4facb31c3c82b6cffffed53ee095af7e'
def report(msg):
 import syslog
 syslog.openlog('e850-isp-trial')
 syslog.syslog(syslog.LOG_NOTICE,msg)
 print(msg,flush=True)
def session_check(outer,inner,parents,rows):
 need(all(re.fullmatch('/dev/pts/[0-9]+',p) for p in (outer,inner)),'tty names')
 need(os.stat(outer).st_rdev in parents,'sudo parent tty')
 allowed={outer[5:],inner[5:],'ttyGS0'}
 actual=[r.split()[1] for r in rows.splitlines()]
 need(all(t in allowed for t in actual),'other session')
 return 'TTY_CHECK outer=%s inner=%s records=%d'%(outer[5:],inner[5:],len(actual))
def sudo_terminals():
 pid=os.getppid()
 result=set()
 for _ in range(4):
  base=P('/proc')/str(pid)
  if (base/'exe').resolve(strict=True)!=P('/usr/bin/sudo'):break
  fields=(base/'stat').read_text().rsplit(')',1)[1].split()
  result.add(int(fields[4]))
  pid=int(fields[1])
 return result
def main(limit):
 need(os.getuid()==0 and 0<limit-time.monotonic()<=130,'expired')
 need(os.isatty(0) and os.isatty(1),'tty')
 code=P('/dev/shm/e850-isp-064c312a5d5fbae2ca/stage.py').read_bytes()
 need(sha(code)=='48c1199d8337e6f6d20f2a1157e195f26b0bd6aa0d3fc8858582a434d9f9c424','source')
 g={'__name__':'preboot'}
 exec(compile(code,'verified_stage','exec'),g)
 dst=g['dst']
 report('STAGE_AUTHENTICATED')
 ops=g['verify']()
 g['owned'](dst)
 for k,(n,h) in g['files'].items():
  g['owned'](dst/k)
  g['checked'](dst/k,h,n)
 need((dst/'authorized').read_bytes()==(g['orig']/'authorized').read_bytes()==b'E850-APPROVED-COLD-TRIAL\n','auth')
 for name,n,h in [('Image-r3',46926148,'7d85aad0f2f50fc253a31e330d9a486a27bd9038f741e24209d7df49341f29f1'),('e850-r3-tmu-trial/ov5647.dtb',161412,'ca0efc62d1850f6a51edc82bdaa49778d5615fc28c793c778acf0fe0794d6feb'),('e850-r3-tmu-trial/trial-initramfs.cpio.gz',2764600,'f58a2acdd16b3ae77880ceb083e8f8eba4bcdd84f11427d087ce6824bb25a855')]:
  f=P('/boot')/name
  need(f.resolve(strict=True)==f and f.stat().st_size==n and sha(f.read_bytes())==h,'boot file '+name)
 need(read('/sys/block/mmcblk0/size')=='122142720' and P('/dev/mmcblk0boot1').is_block_device(),'device')
 with open('/dev/mmcblk0boot1','rb',buffering=0) as f:need(sha(f.read(131072))==envsha,'environment')
 for p in ('/opt/e850-ov-csi-test/authorized','/opt/e850-residual-trial/ov5647/authorized','/opt/e850-residual-trial/dvs/authorized'):
  need(not os.path.lexists(p),'another trial')
 report('STAGE_INPUTS_OK')
 def idle():
  need(not read('/sys/kernel/debug/devices_deferred') and len(read('/proc/modules').splitlines())==77,'modules')
  need(P('/sys/bus/platform/devices/debug-kinfo/driver').is_symlink(),'kinfo')
  need(not cmd('systemctl','list-jobs','--no-legend','--no-pager') and not cmd('systemd-inhibit','--list','--no-legend','--no-pager'),'jobs')
  need(not set(cmd('ps','-eo','comm=').split()).intersection('mousepad nano vi vim emacs gedit code firefox chromium libreoffice make apt apt-get dpkg rsync scp sftp-server dd mkfs.ext4 fsck'.split()),'busy')
  report(session_check(sys.argv[4],os.ttyname(0),sudo_terminals(),cmd('who')))
  need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','storage')
  need(cmd('systemctl','is-system-running')=='running' and read('/sys/class/udc/13600000.dwc3/state')=='configured','system')
 idle()
 prefix=P('/run/e850-platform-startup.kmsg').read_bytes()
 need(sha(prefix)=='bf211e4108c5d2af10faf1ead4a1d442a4ea97a4fcf3b2f13cfc67153f6b9850','prefix')
 fd=os.open('/dev/kmsg',os.O_RDONLY|os.O_NONBLOCK)
 os.lseek(fd,0,0)
 last=None
 def drain():
  nonlocal last
  for _ in range(16000):
   try:b=os.read(fd,65536)
   except BlockingIOError:break
   except BrokenPipeError:
    need(last is None or last<2688,'live gap')
    last=None
    continue
   m=re.match(rb'^\d+,(\d+),\d+,[^;\n]+;([^\n]*)',b)
   need(m and b.endswith(b'\n'),'record')
   seq=int(m[1]);txt=m[2].decode(errors='replace')
   need(seq<=2688 if last is None else seq==last+1,'gap')
   if seq==2688:need(sha(b)=='5e0299b48287db07ad4a22f48b5773f30ff03f84dae14de2530ab30eb3ed275e','anchor')
   last=seq
   need(not(ops['FAULT'].search(txt) and not ops['BENIGN'].search(txt)),'kernel '+str(seq))
  else:raise RuntimeError('record limit')
  need(last!=None and last>=2688,'short')
 drain()
 for _ in range(3):
  print('Temperature',ops['temps'](),flush=True);time.sleep(1)
 idle();ops['state'](False);drain()
 os.sync()
 def io():
  x=read('/sys/class/block/mmcblk0/stat').split();return (int(x[6]),int(x[8]))
 for _ in range(8):
  x=io();time.sleep(.6)
  if x==io() and not x[1]:break
 else:raise RuntimeError('write activity')
 drain();ops['state'](False)
 need(time.monotonic()<limit and read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0','deadline')
 report('ORDERLY_REBOOT_REQUEST '+str(last))
 s.run(['systemctl','reboot'],check=True,timeout=10)
if __name__=='__main__':
 try:main(float(sys.argv[3]))
 except Exception as exc:
  print('STOP',type(exc).__name__,str(exc)[:100],flush=True)
  tb=exc.__traceback__
  while tb.tb_next:tb=tb.tb_next
  frame=exc.__traceback__
  path=[]
  while frame:
   path.append(str(frame.tb_lineno))
   frame=frame.tb_next
  reason=str(exc)[:90] if isinstance(exc,RuntimeError) and re.fullmatch('[a-zA-Z0-9_.: -]+',str(exc)) else type(exc).__name__
  report('TRIAL_STOP '+'.'.join(path)+' '+reason)
  where=exc.__traceback__
  while where.tb_next and where.tb_next.tb_next:where=where.tb_next
  sys.exit(80+where.tb_lineno if where.tb_lineno<125 else 209)

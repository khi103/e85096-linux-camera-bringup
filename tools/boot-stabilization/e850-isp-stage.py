import os,sys,hashlib,stat,shutil,subprocess as s,runpy,time
from pathlib import Path as P
os.umask(0o077)
os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
def need(ok,err):
 if not ok:raise RuntimeError(err)
def read(p):return P(p).read_text().strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(p,h,n):
 with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
  st=os.fstat(f.fileno())
  need(stat.S_ISREG(st.st_mode) and st.st_nlink==(2 if p==orig/'fimc-is.ko' else 1) and st.st_size==n,'stat '+p.name)
  b=f.read(n+1)
  need(len(b)==n and sha(b)==h,'content '+p.name)
  return b
def owned(p):
 st=p.lstat()
 need(p.resolve(strict=True)==p and st.st_uid==st.st_gid==0 and not st.st_mode&0o022,'owner '+p.name)
def syncdir(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
orig=P('/opt/e850-platform')
dst=P('/opt/e850-isp-4225e64c')
tmp=P('/dev/shm/e850-isp-064c312a5d5fbae2ca')
files={
'startup.py':(10478,'f212b6ec40d6d752cfbb57aa07be118f9027da9d9d990c8cd3ada56b70d9c3ee'),
'snapshot.ko':(17224,'bd4ad7a5ae90daf77330064af03de2134ceb35e89410c1dcac49545ccc20341a'),
'startup-plan.json':(28155,'02df8dcbfa70c883f1d5afce8496e54f80a47ce7bc22f9bc2345fe0043d1260b'),
'fimc-is.ko':(7658024,'4225e64c21ab6ecb9bdb01884c4823685f9cf4b64d25bbb7c72a08ee1f47c04b'),
'is-cis-ov5647.ko':(32144,'737f4e00ca75b379566a688d7bb7ceac041ce37d945ebfb40f54c8ddc89a972e'),
'ov5647.dtb':(161412,'e925b82c299bd79f09f6ed0cf26948e599cae5979f39b8bbc27d1c52894df3fb'),
'initramfs.cpio.gz':(2768766,'2e12cdfa42aa4e3ebee64667e0901cfe7dad16fcf3c06ef234d64caf9bd51139'),
'e850-platform.service':(515,'fa3586f4a672d01caef7f191de43b81841cf11f78591bf6fbe5113373076a4bf')}
def verify():
 need(os.geteuid()==0 and sha(read('/proc/sys/kernel/random/boot_id').encode())=='a5466bbd8095350508b447997fa9afe607d10dd78025cdf6fa01731a57f7501a','boot')
 for p in (dst.parent,orig,orig/'authorized',orig/'startup.py',orig/'startup-plan.json'):owned(p)
 need(read('/sys/fs/ext4/mmcblk0p24/errors_count')=='0' and read('/sys/block/mmcblk0boot1/force_ro')=='1','storage')
 need(shutil.disk_usage(dst.parent).free>128*1024**2 and dst.parent.stat().st_dev==P('/').stat().st_dev,'free')
 need(read('/sys/class/net/wlan0/carrier')=='1' and read('/sys/class/udc/13600000.dwc3/state')=='configured','link')
 need(s.check_output(['systemctl','is-system-running'],text=True,timeout=6).strip()=='running','system')
 need(read('/sys/bus/platform/devices/14430000.exynos_is/power/runtime_status')=='suspended','camera busy')
 checked(orig/'startup.py',files['startup.py'][1],10478)
 checked(orig/'startup-plan.json','422772c61eba655d92b2ef4a3dc2b80bda3e37e120d3906d1f4b6fa63af48d16',28228)
 owned(orig/'fimc-is.ko')
 checked(orig/'fimc-is.ko','cfc406694bde25ad3087df1a69dfe534db90fb0655638ba86b6297f1d691be4f',7640472)
 checked(P('/etc/systemd/system/e850-platform.service'),'ff018d056d52e474b2871bff19c4737c50649a70b25c33dd47ac939467496ee2',511)
 ops=runpy.run_path(str(orig/'startup.py'))
 ops['state'](False)
 return ops
def write(name,b):
 p=dst/name
 with p.open('xb') as f:
  f.write(b);f.flush();os.fsync(f.fileno())
 owned(p);checked(p,sha(b),len(b))
def main():
 ops=verify()
 need(tmp.resolve(strict=True)==tmp and tmp.stat().st_uid==1000 and tmp.stat().st_mode&0o777==0o700,'source')
 need(not os.path.lexists(dst),'existing path')
 auth=(orig/'authorized').read_bytes()
 need(auth.strip()==b'E850-APPROVED-COLD-TRIAL','platform authorization')
 inputs={k:checked(tmp/k,h,n) for k,(n,h) in files.items()}
 for _ in range(3):
  print('TMU',ops['temps'](),flush=True)
  time.sleep(1)
 verify()
 dst.mkdir(mode=0o700)
 for key,b in inputs.items():write(key,b)
 syncdir(dst);syncdir(dst.parent)
 new=runpy.run_path(str(dst/'startup.py'))
 new['state'](False);new['dt_preflight']()
 paths=new['files']()
 need(len(paths)==21 and paths['fimc_is']==dst/'fimc-is.ko' and paths['is_cis_ov5647']==dst/'is-cis-ov5647.ko','selection')
 need(all(new['live'](n) for n in new['PLAN']['baseline']),'baseline')
 verify()
 write('authorized',auth);syncdir(dst)
 need(set(p.name for p in dst.iterdir())==set(files)|{'authorized'},'layout')
 print('ISP_ROOT_STAGE_PASS_21_NO_LOAD',flush=True)
if __name__=='__main__':
 try:main()
 except Exception as exc:
  print('STAGE_STOP',type(exc).__name__,str(exc)[:150],flush=True)
  tb=exc.__traceback__
  while tb.tb_next:tb=tb.tb_next
  sys.exit(80+tb.tb_lineno if tb.tb_lineno<125 else 209)

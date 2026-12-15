# 일반 부팅과 독립된 후보 전송

689ae83에서 기존 [ITMON 원본 및 후보](20261215-itmon-pair_KO.md)와 [카메라 수정본](20261215-isp-bounds_KO.md), [별도 DTB](20261215-ov-dvfs-table_KO.md)를 준비했다. 일회 시험을 위한 보관 절차다. 기본 부팅 파일이나 서비스에서 아래 RAM 경로를 참조하지 않는다. 코드는 WSL Ubuntu 관리 환경에서 보존한 입력을 사용한다. 전송 함수가 Windows 전용 SSH 설정을 사용하고 호스트 키를 대조한다. 대상의 인증 자료를 전송하지 않는다. 전송 실행 여부와 해시는 [실험 기록](../EXPERIMENT_LOG.md)에 구분한다.

### 보드 현행 부팅 확인

```bash
python3 -I - live <<'PY'
import subprocess,base64,hashlib,runpy,sys,re
from pathlib import Path
m=runpy.run_path('tools/desktop/install-remote.py')
port=type('Win',(),{'POWERSHELL':'powershell.exe'})
cfg='test' if sys.argv[1]=='dry' else m['windows'](port,r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
cmd="""set -eu
test "$(id -u)" -ge 1000
p=/proc/device-tree/exynos_is@14440000
test -d "$p" && test -r "$p" && test -x "$p"
test -e "$p/compatible"
if test -e "$p/is_dvfs";then echo TABLE=PRESENT;else echo TABLE=ABSENT;fi
test -r "$p/vender/front_sensor_id"
printf "STATE="; systemctl is-system-running || true
printf "SPACE="; df -B1 --output=avail /boot|tail -1
printf "ITMON="; test -e /proc/device-tree/ITMON@0/samsung,exynos3830-static-itmon && echo Y || echo N
printf "ENV="; tr -d '\\n' </proc/sys/kernel/random/boot_id |sha256sum |cut -c1-16
printf "BOOT="; sha256sum /boot/e850-r3-tmu-trial/ov5647.dtb|cut -c1-16
od -An -tu1 "$p/vender/front_sensor_id"
od -An -tu1 /proc/device-tree/is_sensor1@14410000/scenario
readlink -e /sys/module/fimc_is
"""
subprocess.run(['bash','-n','-c',cmd],check=True)
r=subprocess.run(['ssh.exe','-T','-o','BatchMode=yes','-o','ConnectTimeout=7','-F',cfg,'e850',cmd],capture_output=True,timeout=22)
print('SSH',r.returncode,len(r.stderr),r.stdout.decode()[:350])
if r.returncode:sys.exit(1)
PY
```

### RAM 전송 및 별도 읽기

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import runpy,sys,json,hashlib,os,ast
os.umask(0o077)
ns=runpy.run_path(sys.argv[1])
pr=Path.home()/'.local/share/e850-evidence'
prev=pr/'e850-platform-boot-4c1dbfce19'
boot=json.loads(ns['checked'](prev/'restored-boot.json','7bac1422506d81266e3148b6c0ba75443a2d8a129f8ce0a637003b0fbe4c51ef',484))['boot']
status=json.loads(ns['checked'](pr/'e850-tmu-status-acea5d10c6c1.json','4404fe68e1f0f7d301cfb9d5eb308303aee54c39a9e6f432039122707de06fd5',16384))
assert status['boot_sha256']==hashlib.sha256(boot.encode()).hexdigest() and status['boot_sha256'].startswith('207377fd2e5c25f7')
print([s for s in status['details'] if s.startswith(('HDHASH=','LOGHASH=','LOGSIZE=','LAST=','START=','LIVE=','FAILED=','EXT4='))])
f,ctx=ns['context']()
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
assert ns['checked'](prev/'after-boot1-env.complete.bin',ns['sha'](env),131072)==env
assert promote.env_check(env,saved,new)==[(0,5),(65536,4)]

parts,cam,orig,dst=ns['integration_files'](f,plan,manifest)
blob=b''.join([*parts.values(),*cam.values()])
print('PAYLOAD',f.ident(blob),[(n,len(v)) for n,v in cam.items()])
print('bootfiles',[(q['target_path'],q['bytes']) for q in prof['boot_files']])
print('key',list(mf.keys())[:8])
for path in (pr/'e850-ov-dvfs-0cjrhva4/ov5647-dvfs.dtb',Path('/tmp/e850-ispbound-WUZKSOfA/ov5647-xchoe938/fimc-is.ko')):
 assert path.stat().st_nlink==1
import subprocess
assert f.ident(blob)==[10836141,'ee7679345e5df787b073897c1c7409679b069659d3ded576e582372988d0a0d9']
h=ns['sha'](blob)
tmp='/dev/shm/e850-prepare-'+h[:20]
remote=runpy.run_path(str(Path(sys.argv[1]).resolve().parents[1]/'desktop/install-remote.py'))
cfg=remote['windows'](type('Win',(),{'POWERSHELL':'powershell.exe'}),r'Join-Path $env:LOCALAPPDATA E850Remote\ssh_config')
def query(cmd):
 subprocess.run(['bash','-n','-c',cmd],check=True)
 return subprocess.check_output(['ssh.exe','-T','-F',cfg,'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','e850',cmd],timeout=22).decode().strip()
state='test "$(tr -d "\\n" </proc/sys/kernel/random/boot_id | sha256sum | cut -d" " -f1)" = '+status['boot_sha256']+' && test "$(id -u)" -ge 1000 && test "$(findmnt -n -o FSTYPE /dev/shm)" = tmpfs'
assert query(state+' && test ! -e '+tmp+' && test ! -L '+tmp+' && test "$(df -B1 --output=avail /dev/shm |tail -1)" -gt 50000000 && echo READY')=='READY'
assert ns['csi_transfer'](blob,tmp)==cfg
assert query(state+' && test -f '+tmp+' && test ! -L '+tmp+' && test "$(stat -c %a:%s:%h '+tmp+')" = 600:10836141:1 && sha256sum '+tmp)==h+'  '+tmp
print('SSH_TMPFS_READBACK_PASS',len(blob),h)

PY
```

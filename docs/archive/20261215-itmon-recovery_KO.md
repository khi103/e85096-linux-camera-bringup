# ITMON 부팅 파일 교환 전후의 복구 경로 검사

기준 a145cc5. [기존 경로와 20개 파일의 해시](20261215-itmon-pair_KO.md)를 사용했다. 보드에는 후보 폴더를 만들지 않았다. 아래는 WSL에서 과거 UART 기록을 재생한 결과다. 실보드에서 UART로 명령을 전송하거나 부팅한 결과로 간주하면 안 된다.

| 대상 | DTB CRC32 | initramfs CRC32 | 의미 |
|---|---|---|---|
| 과거 I²C 수정 전 | 65522f5b | 1eb20199 | 기존 RAM 편집 분기 전용 |
| 현재 원본 | 2f08224f | 1eb20199 | 교환 후 별도 폴더에서 원본을 읽는 경우 |
| 일반 부팅 크기 후보 | b94ad730 | ca7e75b9 | 교환 전 별도 폴더에서 후보를 읽는 경우 |
| 과거 일회 시험 | 7e3f0c77 | beb317d2 | 재포장 전 크기, 원래 분기 유지 |

별도 폴더는 /boot/e850-r3-tmu-trial.next-itmon으로 고정한다. 교환 후에도 백업이 같은 경로에 남아야 한다. 이름 변경이나 삭제가 있으면 이 경로는 쓸 수 없다. 고정 커널 Image-r3와 CPU 8개 배치, 휘발성 인자 및 FDT 판독은 기존 검증을 유지한다. 이미 I²C가 수정된 원본이나 후보에는 과거 I²C 편집을 중복 적용하지 않는다. 두 폴더는 전체 내용, 파일 개수, 크기, CRC, 기호 링크·하드 링크를 확인한다. 실제 전환 전에 양쪽 상태와 권한·확장 속성·전원 복구 가능성을 보드에서 재검증해야 한다.

[기존 제어기](../../tools/boot-stabilization/e850-ov-functional-trial.py)에서 검토용 함수만 추가했다. 실기기로 연결하는 새 인자는 없다. 아래 WSL 관리 환경에서 첫 인자는 제어기 경로다. 원본 시험의 52개 명령을 재생하고, 두 재포장 역할은 DTB와 initramfs 네 응답만 모의로 바꿨다. 기존 실제 파서와 configure_extended_args, 임시 키 처리 및 FDT 검사를 사용했다. 디스크 쓰기·실제 UART 전송·부팅·복구 성공은 검증 범위 밖이다.

### WSL Ubuntu 실행 이력

```bash
wsl.exe --distribution Ubuntu-24.04 --user root --exec /usr/bin/env HOME="$HOME" /usr/bin/python3 -I - "$PWD/tools/boot-stabilization/e850-ov-functional-trial.py" <<'PY'
from pathlib import Path
import sys,runpy,inspect,re
ns=runpy.run_path(sys.argv[1])
f,ctx=ns['context']()
z,promote,ins,x,mf,new,env=ctx
t,r,cold,prep,integration,r15,prof,plan,manifest,packet,k=z
base,r20,probe,resume,ctl,e,rr,m,kit,d,a,b,default,saved,expected,deploy,required=x
root=Path('/tmp/e850-itmon-pair-7bnqyoow')
folders={k:ns['itmon_pair_files'](root/k,k) for k in ('candidate','current')}
assert {k for k in folders['current'] if folders['current'][k]!=folders['candidate'][k]}=={'ov5647.dtb','trial-initramfs.cpio.gz','boot-identity.json','trial-boot-plan.json'}
def reject(call):
 try:call()
 except (RuntimeError,ValueError):return
 raise AssertionError('accepted mismatch')
for k in folders:
 reject(lambda:ns['itmon_pair_files'](root/k,'current' if k=='candidate' else 'candidate'))
p=Path.home()/'.local/share/e850-evidence/e850-itmon-boot-26b625d472/session.log'
raw=ns['checked'](p,'ac69f646847a424914c99af006d9b72b96c1a90a49d30e2105f0e2a51a63ed63',97216).decode(errors='replace').replace('\r','')
text=raw[raw.index('[HOST] U-Boot: ext4load'):raw.index('[HOST] ITMON_RAM_CRC_AND_FDT_PASS')]
entries=[s.split('\n',1) for s in text.split('[HOST] U-Boot: ')[1:]]
assert len(entries)>40
print(integration.configure_extended_args.__code__.co_names)
class Mock:
 read_env_value=staticmethod(a.read_env_value)
 check_crc=staticmethod(a.check_crc)
 verify_header=staticmethod(a.verify_header)
 note=staticmethod(lambda *args:None)
 def __init__(self,role,bad):
  self.role=role;self.index=0;self.bad=bad
 def command(self,fd,cmd,*args,**kwargs):
  i=self.index;self.index+=1
  old,resp=entries[i]
  if self.role and i in (2,3,4,5):
   j=int(i>=4)
   addr=(0x8c000000,0x8c300000)[j]
   n=(161412,2764600)[j]
   if i%2:
    assert cmd=='crc32 %x %x'%(addr,n)
    crc={'candidate':('b94ad730','ca7e75b9'),'current':('2f08224f','1eb20199')}[self.role][j]
    if i==self.bad:crc='65522f5b' if not j else '00000000'
    return 'CRC32 for %x ... %x ==> %s\n'%(addr,addr+n-1,crc)
   assert cmd=='ext4load mmc 0:18 %x /boot/e850-r3-tmu-trial.next-itmon/%s'%(addr,('ov5647.dtb','trial-initramfs.cpio.gz')[j])
   return '%d bytes read in 10 ms\n'%(n-(i==self.bad))
  if cmd!=old:
   m1=re.search(r'setenv (r[0-9a-f]{4})0 ',cmd) if i==6 else None
   if m1:self.token=m1.group(1)
   if hasattr(self,'token'):
    old=old.replace('r08da',self.token);resp=resp.replace('r08da',self.token)
  if cmd!=old:raise ValueError('command mismatch '+str(i)+' '+cmd[:16])
  return resp.split('[HOST]')[0] if i!=self.bad else ''
def run(role,bad=None):
 obj=Mock(role,bad)
 cmd=ns['i2c_loaded'](obj,None,resume,integration,plan,new,itmon=role is None,pair=role)
 assert obj.index==len(entries) and cmd=='booti 0x80000000 0x8c300000:'+('0x2a2f38' if role else '0x2a38cf')+' 0x8c000000'
run(None)
for role in folders:
 run(role)
 for bad in (0,1,2,3,4,5,len(entries)-2,len(entries)-1):
  reject(lambda:run(role,bad))
reject(lambda:ns['i2c_loaded'](None,None,resume,integration,plan,new,itmon=True,pair='current'))
print('PAIR_HOST_PASS',len(entries),'UART_REPLAY + 2 MIXED REPLAYS / 19 NEGATIVE')

PY
```

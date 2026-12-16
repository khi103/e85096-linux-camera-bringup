# Exynos ISP의 파일 구조를 직접 만들 수 있는 범위

dba1dce 기준. [공식 입력](20261215-isp-source_KO.md)과 [기존 표 해석 시험](20261216-isp-layout_KO.md)에 이어 [OV 후보](20261216-isp-tuning_KO.md)의 세 함수 e850_setfile_layout, parse_setfile_header, parse_setfile_info를 WSL Ubuntu에서 추출해 시험했다. 기존 시험에서 대역 처리했던 마지막 함수까지 사용했다. 커널 주변 구조는 대역이며 실제 DDK, 센서, 하드웨어는 동작시키지 않았다.

## 무엇을 만들었나

- 공식 ISV8 PF01 예시의 헤더, 설계 비트, 세 시나리오 표 직렬화, 개수 표, 다섯 항목의 상대 위치와 길이를 계산해 앞 920바이트를 재구성했다. 원본에서 얻은 선택값, 3AA/ISP 두 항목, MCSC 한 항목, VRA 두 항목과 마지막 64바이트를 보존했다. 출력은 메모리에만 존재한다.
- 세 파일 모두 전체 바이트가 원본과 같았다. 5E9와 GM1SP는 원본이 같아 서로 다른 입력은 두 종류다. 각 파일에서 3×70개 인덱스가 범위 안에 있고 나머지 칸이 미사용 값이며 파서가 계산한 주소와 길이가 모두 일치했다. 블록 누락·길이 오류·잘못된 선택에 대한 네 음성 사례는 호스트 조립 함수에서 거부했다.
- hardware/is-hw-3aa.c의 is_hw_3aa_load_setfile은 V3에서 flag를 true로 하고 interface/is-interface-ddk.c의 is_lib_isp_create_tune_set은 이를 lib_tune_set.decrypt_flag에 전달한다. 드라이버에 보이는 lib_tune_set은 인덱스·주소·크기·플래그를 넘긴다. 이 플래그만으로 실제 암호화 알고리즘, 키 요구 여부나 서명을 단정할 수 없다. 327440바이트짜리 두 항목의 내부 매개변수와 생성 방법은 이 시험으로 알 수 없다.
- OV5647에 필요한 센서·렌즈별 보정값과 모드 매핑, DDK가 받는 내부 형식 및 생성 절차는 여전히 미확보다. 다른 센서의 내용을 전용 값으로 간주하지 않는다. 임의로 내용을 교체해 보드에 적재하지 않는다. [공급처 확인 목록](20261216-isp-tuning_KO.md)에서 초기 파일 자체 또는 승인된 생성 도구와 지원 모드가 필요하다.

## WSL Ubuntu 실험 기록

아래는 기존 임시 디렉터리를 사용한 개발 이력이다. 신규 보드 설치용 파일을 출력하지 않는다. dry는 모의 입력과 컴파일만, live는 호스트에서 공식 비교본 대조까지 수행한다.

```text
shape + 4 negatives PASS
4h5yc byte match and parse PASS 656956 9427d5eaab95
5e9 byte match and parse PASS 656956 cc0a48683151
gm1sp byte match and parse PASS 656956 cc0a48683151
```

```bash
python3 -I - live <<'PY'
from pathlib import Path
import hashlib,struct,subprocess,tempfile
root=Path('/tmp/e850-ispcals-QTUwxQWm/ov5647-xchoe938/drivers/media/platform/exynos/camera')
src=(root/'is-device-ischain.c').read_text()
hw=(root/'hardware/is-hw-control.c').read_text()
h=(root/'hardware/is-hw-control.h').read_text()
def section(s,a,b):return s[s.index(a):s.index(b,s.index(a))]
def pack(maps,blocks,tail):
 counts=(2,1,2)
 if len(maps)!=3 or len(blocks)!=5 or len(tail)!=64:raise ValueError
 table=bytearray()
 for row,count in zip(maps,counts):
  if len(row)!=70 or any(not 0<=v<count for v in row):raise ValueError
  table+=struct.pack('<70I',*row)
 table+=struct.pack('<3I',*counts)
 size=0
 for block,required in zip(blocks,(327440,327440,972,60,60)):
  if len(block)!=required:raise ValueError
  table+=struct.pack('<II',size,len(block))
  size+=len(block)
 return struct.pack('<II4s4sIII',0x12345679,0x608,b'ISV8',b'PF01',70,3,28+len(table))+table+b''.join(blocks)+tail
maps=[[0]*70 for _ in range(3)]
blocks=[bytes(n) for n in (327440,327440,972,60,60)]
assert len(pack(maps,blocks,bytes(64)))==656956
for bad in [(maps,blocks[:-1],bytes(64)),(maps,blocks,bytes(63)),(maps,blocks[:-1]+[bytes(59)],bytes(64)),([maps[0],[1]*70,maps[2]],blocks,bytes(64))]:
 try:pack(*bad)
 except ValueError:continue
 raise AssertionError
print('shape + 4 negatives PASS',flush=True)
code=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32;
typedef unsigned long ulong;
struct is_binary {void *data;size_t size;};
#define SETFILE_V2 2
#define SETFILE_V3 3
#define merr_hw(...)
#define mserr_hw(...)
#define msdbg_hw(...)
#define err_hw(...)
#define info_hw(...)
#define dbg_hw(...)
'''
code+='\n'.join(x for x in h.splitlines() if x.startswith(('#define SET_FILE_MAGIC_NUMBER','#define IS_MAX_SCENARIO','#define IS_MAX_SETFILE')))+'\n'
code+=section(h,'struct __setfile_header_ver_2 {','struct is_clk_gate {')
code+=r'''
enum exynos_sensor_position {FRONT=1};
struct is_hardware {enum exynos_sensor_position sensor_position[1];};
struct is_hw_ip {struct is_hardware *hardware;struct is_hw_ip_setfile setfile[2];};
'''
code+=section(src,'static int e850_setfile_layout','static int is_ischain_loadsetf')
code+=section(hw,'static int parse_setfile_header','static void set_hw_slots_bit')
code+=r'''
int main(void) {
 struct is_hardware hw={{FRONT}};
 struct is_setfile_header hdr={0};
 unsigned char *b=malloc(656956);
 assert(b && fread(b,1,656956,stdin)==656956 && fgetc(stdin)==EOF);
 struct is_binary bin={b,656956};
 assert(!e850_setfile_layout(&bin));
 assert(!parse_setfile_header((ulong)b,&hdr));
 assert(hdr.num_ips==3 && hdr.num_scenarios==70 && hdr.designed_bits==0x608);
 struct __setfile_table_entry *entry=(void*)hdr.setfile_table_base;
 u32 num[]={2,1,2},size[]={327440,972,60};
 unsigned char *p=b+920;
 for(int ip=0;ip<3;ip++){
  struct is_hw_ip obj={.hardware=&hw};
  assert(!parse_setfile_info(&obj,hdr,0,ip,entry));
  struct is_hw_ip_setfile *f=&obj.setfile[FRONT];
  assert(f->using_count==num[ip] && f->version==SETFILE_V3);
  for(int i=0;i<70;i++)assert(f->index[i]<num[ip]);
  for(int i=70;i<128;i++)assert(f->index[i]==UINT32_MAX);
  for(int j=0;j<num[ip];j++){
   assert(f->table[j].addr==(ulong)p && f->table[j].size==size[ip]);
   p+=size[ip];
  }
  entry+=num[ip];
 }
 assert(p==b+656956-64);
 free(b);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/parse'
 subprocess.run(['cc','-x','c','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-o',exe,'-'],input=code.encode(),check=True)
 if __import__('sys').argv[1]=='live':
  path='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
  ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
  for model in ('4h5yc','5e9','gm1sp'):
   b=subprocess.check_output(['git','-C',path,'show',ref+'setfile_'+model+'.bin'])
   digest=hashlib.sha256(b).hexdigest()
   assert digest==('9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26' if model=='4h5yc' else 'cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')
   rows=[struct.unpack_from('<70I',b,28+i*280) for i in range(3)]
   parts=[b[920+o:920+o+n] for o,n in struct.iter_unpack('<II',b[880:920])]
   rebuilt=pack(rows,parts,b[-64:])
   assert rebuilt==b
   subprocess.run([exe],input=rebuilt,check=True)
   print(model,'byte match and parse PASS',len(rebuilt),digest[:12])
PY
```

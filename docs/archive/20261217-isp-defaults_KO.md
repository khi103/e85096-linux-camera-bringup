
# OV5647 ISP 기본값과 타 센서 변환, 전용 입력 제작

2026-12-17 KST · e8bffde 다음 실험. 실제 촬영 전 세 후보를 순서대로 검토했다. 세 경로 모두 현 시점의 실물 설치 절차에서 제외한다. [현재 Xfce 결과](20261217-isp-icon_KO.md)와 정상 RAW 경로는 그대로다. 실기기에서 ISP를 켜거나 펌웨어를 적재하지 않았다.

## 1. 기본값

- 2dcee40e… 후보의 실제 Android Clang .cmd에서 컴파일 옵션을 가져왔다. DISABLE_SETFILE을 정의하면 is-interface-wrap.c의 is_hardware_load_setfile 호출 1개와 is_hardware_apply_setfile 호출 2개가 모두 사라진다. is_hardware_grp_shot 호출은 남는다. MCSC, 3AA, ISP의 전처리 출력은 각각 옵션 전후에 동일했다. 이 매크로 자체는 기본 계수를 생성하지 않는다.
- 기존 학생 입력 검사 패치에서 e850_setfile_layout 정의만 조건부로 빠지고 전원 요청 전 호출이 남아 컴파일이 실패했다. [추가 패치](../../tools/boot-stabilization/isp-no-setfile-build.patch)는 c3849290…의 is-device-ischain.c 사본에 한 번만 적용한다. 해당 옵션이 켜진 단일 전면 OV5647 구성에서는 MCSC 선택을 할 수 없으므로 전원 요청 전에 -EOPNOTSUPP로 원인을 알린다. 정상 설정의 전원 전 검사는 로그의 __LINE__ 2921→2929 외에 전처리 결과가 같다. 커널 기본 설정은 바꾸지 않았다. 과거의 원본, RAW 및 다른 센서에 적용하지 않았다.
- 패치 SHA256 7b40890acbbc175a3d2e5d9776e7e7baa56582d113731a9e554584083469491c, 수정 소스 11985d4ed5be67e3674206eb9c25f57f3bde4efaca88b170a7c81d579bf4ba13. /tmp/e850-no-setfile-j1vp6gxv의 normal.o 1187244 B d466f355ea017d4ce3a01cc9ff67e1db8a102a43184437f4e3adbbff8d64dc16, disabled.o 1172220 B 691164a93c41f98d0c3f0ac23a12560b3ce02d7c644d14727351019830c35cd6. 두 구성 모두 미사용 LME·YPP 함수 경고 5개를 남겼다. 카메라 전체 모듈 링크와 보드 부팅은 하지 않았다.
- 전원 전 검사를 거치지 않는 독립 호스트 대역에서 실제 삼성 적용 함수와 [현행 MCSC 선택 검사](20261216-isp-mcsc-frame_KO.md)를 추출했다. WSL ASan·UBSan와 ARM64 QEMU 모두 미선택 시 -EINVAL, 972 B MCSC 적재만으로도 -EINVAL, 시나리오 선택까지 한 경우에만 출력부의 선택 검사가 통과했다. 3AA using_count가 0이면 apply가 0을 반환해도 튜닝 적용과 센서 보정 읽기 호출이 없다. ISP는 같은 hw_map에 3AA가 있으면 먼저 반환한다. 모의 3AA 입력을 등록한 대조군에서는 apply·load_cal·get_cal 각 1회였다. 이 결과는 DDK 자체의 내장 기본값 유무를 판정하지 못한다. 벤더 원본의 무검사 포인터 사용을 복원하지 않는다.

## 2. 기존 센서 파일에서 변환

[삼성 Android 13 erd850](20261215-isp-source_KO.md)의 4H5YC와 5E9 각각의 두 327440 B 항목을 대조했다. 선택 번호 0과 1의 의미가 동일하다고 확정하지 않고, 단순 치환 가설이 다른 번호에서도 원본을 맞히는지 시험했다. 4 B는 비교 단위이며 실제 필드 폭은 미확정이다.

| 81860개 워드의 값 패턴 | 수 |
|---|---:|
| 네 입력 공통 | 68787 |
| 선택 번호에 관계없이 센서별로 일정 | 9703 |
| 센서에 관계없이 선택 번호별로 일정 | 4 |
| 나머지 조합 | 3366 |

혼합 3366개 중 3355개는 센서 간 정수 차이도 선택 번호에 따라 바뀌었다. 한 번호에서 차이 나는 워드만 찾아 그 대상값을 다른 번호에 이식했을 때, 보류해 둔 대상 원본과 불일치한 개수는 4H5YC→5E9의 0번 2297, 1번 1837, 역방향 0번 2985, 1번 2573개였다. 이 방법으로는 출처가 확인된 두 입력조차 상호 복원하지 못한다. 변환물을 보관하거나 장치에 적재하지 않았다.

## 3. 전용 입력을 직접 제작한 범위

- [OV5647 공식 공개 참조 데이터](https://github.com/raspberrypi/libcamera/blob/670581c2f85fed5b4596bc19275748a7b8316579/src/ipa/rpi/vc4/data/ov5647.json)의 rpi.contrast.gamma_curve를 [삼성 N23 제어 변환](https://gitlab.com/Linaro/96boards/e850-96/platform/vendor/samsung_slsi/-/blob/11e9c19afbbe6c39da0a7bf32a2d17a5a77087fb/exynos/camera/N23/core/src/common_v2/ExynosCameraMetadataConverter.cpp#L3397)에 맞춰 변환했다. 이 프로필은 bcm2835 대상이다. 보드의 렌즈 실측과 장면에 따른 동적 보정은 포함하지 않는다. [기존 색 입력과 취득법](20261217-ov5647-color_KO.md)을 사용한다.
- [reference_tonemap](../../tools/desktop/e850_ov5647_color.py)은 점 33개에서 양옆 점과 기울기가 같은 (5120,18051)만 제거한 뒤 65535로 나눠 32쌍을 만든다. [요청·회신 코드](../../tools/desktop/e850-isp-frame.c)는 31S 검증 후 대비 곡선을 RGB 세 채널에 설정하고, 요청 및 프레임 번호가 맞는 회신과 대조한다. 엄격한 일치는 진단용이다. 실제 장치에서 다른 값을 회신하면 양자화·지원 여부를 별도로 해석한다. 앱에 자동 적용하지 않았다.
- 실커널과 N23의 8개 필드 위치·모드 번호 일치. 16비트 전체 65536점에서 구간 선형 보간의 최대 차이 0.001809455 코드 미만. WSL·QEMU 각각 3000·4700·6500 K의 기존 색 제어와 결합했고 조합당 오류 검사 72건을 통과했다. 회신은 대역이다. 실제 색 재현을 측정하지 않았다.
- 두 센서, 네 초기 보정 블록에서 리틀엔디언 float 32쌍의 입력 좌표가 0부터 1까지 증가하는 패턴 및 N23 FAST 기본 반복 패턴은 모두 0건이었다. 다른 부호화나 다른 버전을 배제하지 않는다. [기존 V3 예제 조립기](20261216-isp-pack_KO.md)의 327440 B 자리에 빈 블록, 784 B 프레임 제어, 972 B 출력 계수를 대입한 음성 시험은 세 가지 모두 길이 검사에서 거부했다. 보드에서 파일을 읽어 실패한 실험은 아니다. ISV8 PF01·OV5647·S5E3830 조합의 추가 공개 검색으로도 내부 생성 규격을 확인하지 못했다.
- WSL ~/.local/share/e850-evidence/e850-inactive-tonemap-9f4aov24에 아래 세 파일을 비공개 보존했다. Library 미연결. 이 폴더에 배포용 setfile_ov5647.bin은 없다. 다음 실물 입력은 [공급처 확인 사양](20261216-isp-tuning_KO.md)과 맞는 전면 모듈의 3AA·ISP 데이터 또는 생성 도구·보정 절차다. 실제 센서 소유권과 감시가 연결된 ISP 생산자도 필요하다.

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| ov5647-n23.tonemap | 784 | 282388e2f10094c507ebe0554472e9e01ecd2aadcc0a4a65b14a3376a1badaef |
| output.mcsc | 972 | d4b27e5fd984c93751093d65dd04809846b237bdc07b937552cd8c5781cd4a79 |
| libe850-frame.so | 71912 | 23a7a41f5c51cfe52f0f44fda0d19d30b747f875d2e2c70aaa320f8acf2fa02b |

## WSL Ubuntu 실행 이력

로그에 쓰인 임시 경로는 당시의 검증본이다. 설치 명령이 아니다. 소스 HEAD와 해시가 다를 때 패치를 중복 적용하지 않는다. 대역의 DDK 호출은 하드웨어를 사용하지 않는다.

### 실제 컴파일 옵션 대조

WSL Ubuntu · SHA256 `f33b1a105145d662324bfad9684b5d46bd3cdf2c3a7b9f6e33699cc7f876fd24`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as sp,shlex,hashlib,re
w=P('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera')
compiler=P.home()/'soc-project/toolchains/clang-r450784e/bin/clang'
for f in ['is-device-ischain','is-interface-wrap','hardware/is-hw-mcscaler-v3','hardware/is-hw-3aa','hardware/is-hw-isp']:
 p=w/(f+'.c')
 cmd=shlex.split(p.with_name('.'+p.stem+'.o.cmd').read_text().splitlines()[0].split(' := ')[1])
 assert cmd[0]=='clang' and cmd[1].startswith('-Wp,-MMD,') and cmd[-4:]==['-c','-o',str(p.with_suffix('.o')),str(p)]
 args=cmd[2:-4]
 assert not any(x.startswith(('-Wp,','-o','-MD','-MF','-save-temps','-Xclang','-load','@')) for x in args)
 print(f,hashlib.sha256(p.read_bytes()).hexdigest()[:12])
 for flag in [[],['-DDISABLE_SETFILE']]:
  def run(opts):
   return sp.run([compiler,*args,*flag,*opts,p],cwd=w.parents[4]/'build',text=True,capture_output=True,timeout=30)
  if f=='is-device-ischain':
   r=run(['-fsyntax-only'])
   print('syntax',bool(flag),r.returncode,[s.split('error:')[-1][:115] for s in r.stderr.splitlines() if 'error:' in s][:4])
   if not flag:assert r.returncode==0
  r=run(['-E','-P'])
  assert not r.returncode,r.stderr[:300]
  s=r.stdout
  if f=='is-device-ischain':
   print('definition/calls',s.count('static int e850_setfile_layout('),s.count('e850_setfile_layout(&bin)'),s.count('e850_ov5647_isp_inputs(device);'))
  elif f=='is-interface-wrap':
   print('load/apply/shot',*[len(re.findall('ret = '+x+r'\(',s)) for x in ('is_hardware_load_setfile','is_hardware_apply_setfile','is_hardware_grp_shot')])
  else:
   print('preprocessed',bool(flag),hashlib.sha256(s.encode()).hexdigest()[:16])
   if not flag:baseline=s
   else:assert baseline==s
PY
```

### 조건부 컴파일 수정 및 객체 생성

WSL Ubuntu · SHA256 `81b45bd21dda272eba6368ddd3c294e6f1caf2af3dc2461d71903e738029140f`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as sp,shlex,hashlib,re
w=P('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera')
compiler=P.home()/'soc-project/toolchains/clang-r450784e/bin/clang'
import tempfile,shutil
d=P(tempfile.mkdtemp(prefix='e850-no-setfile-'))
p=w/'is-device-ischain.c'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='c384929099540d24a8f3257dee95e026701e4110de6cf27f5630f63f017696e1'
new=d/'drivers/media/platform/exynos/camera/is-device-ischain.c'
new.parent.mkdir(parents=True)
shutil.copyfile(p,new)
patch=P('tools/boot-stabilization/isp-no-setfile-build.patch').resolve()
sp.run(['git','apply','--check','--unidiff-zero',patch],cwd=d,check=True)
sp.run(['git','apply','--unidiff-zero',patch],cwd=d,check=True)
print(d,hashlib.sha256(new.read_bytes()).hexdigest(),hashlib.sha256(patch.read_bytes()).hexdigest())
cmd=shlex.split(p.with_name('.'+p.stem+'.o.cmd').read_text().splitlines()[0].split(' := ')[1])
assert cmd[0]=='clang' and cmd[1].startswith('-Wp,-MMD,') and cmd[-4:]==['-c','-o',str(p.with_suffix('.o')),str(p)]
args=cmd[2:-4]
assert not any(x.startswith(('-Wp,','-o','-MD','-MF','-save-temps','-Xclang','-load','@')) for x in args)
for disabled in (False,True):
 opts=[compiler,*args,'-iquote',str(w)]+(['-DDISABLE_SETFILE'] if disabled else [])
 def run(*flags):
  return sp.run([*opts,*flags],cwd=w.parents[4]/'build',check=True,text=True,stdout=sp.PIPE).stdout
 target=d/('disabled.o' if disabled else 'normal.o')
 run('-c',new,'-o',target)
 out=run('-E','-P',new)
 assert out.count('e850_ov5647_isp_inputs(device);')==1
 assert out.count('e850_setfile_layout(&bin)')==(0 if disabled else 2)
 assert ('OV5647 ISP requires an MCSC tuning selection' in out)==disabled
 if not disabled:
  before=run('-E','-P',p)
  def helper(s):return s.split('static int e850_ov5647_isp_inputs(',1)[1].split('\n}',1)[0]
  assert helper(before).count('__func__, 2921, inputs[i].name')==1
  assert helper(before).replace('__func__, 2921, inputs[i].name','__func__, 2929, inputs[i].name')==helper(out)
 print(disabled,target.stat().st_size,hashlib.sha256(target.read_bytes()).hexdigest())
PY
```

### 출력 선택과 초기 보정 호출

WSL Ubuntu · SHA256 `cdc7ef957467d73841b1468b9627f32e7f80527f9b73d4d128ed3cb73a276c3d`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import subprocess as sp,hashlib,tempfile
d=P('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera')/'hardware'
a=P('docs/archive/20261216-isp-tuning_KO.md').read_bytes()
assert hashlib.sha256(a).hexdigest()=='00b6776cd7a835b8100bf45dc4ba6ab4a8bb008cf12165283b105853e23e8bcd'
def source(file,start,end):
 s=(d/('is-hw-'+file+'.c')).read_text()
 i=s.index(start)
 return s[i:s.index(end,i)]
u=a.decode().split("stubs=r'''")[1:]
assert len(u)==2
core,mc=[x.split("'''")[0] for x in u]
code=core+mc[mc.index('#include <string.h>'):]
code+=source('3aa','static int is_hw_3aa_apply_setfile(','static int is_hw_3aa_delete_setfile(')
code+=source('isp','static int is_hw_isp_apply_setfile(','static int is_hw_isp_delete_setfile(')
code+=source('mcscaler-v3','static int is_hw_mcsc_load_setfile(','static int is_hw_mcsc_delete_setfile(')
guard=source('mcscaler-v3','position = hw_ip->hardware->sensor_position[instance];\n\tif (position >= SENSOR_POSITION_MAX ||','for (i = MCSC_OUTPUT0;')
code+=r'''
static int selected(struct is_hw_ip *hw_ip,u32 instance) {
 struct is_hw_mcsc *hw_mcsc=hw_ip->priv_info;u32 position;
''' + guard + r'''
 return 0;
}
int main(void){
 struct hw h={{FRONT}};
 static struct is_hw_mcsc m;
 struct is_hw_3aa a={0};
 struct is_hw_isp b={0};
 struct is_hw_ip aa={.id=1,.state=1,.hardware=&h,.priv_info=&a},
  isp={.id=3,.state=1,.hardware=&h,.priv_info=&b},
  out={.id=4,.state=1,.hardware=&h,.priv_info=&m};
 struct is_hw_ip_setfile *f=&out.setfile[FRONT];
 struct hw_mcsc_setfile raw={0};
 assert(fread(&raw,1,sizeof raw,stdin)==972 && fgetc(stdin)==EOF);
 ulong map=2|8|16;
 assert(is_hw_3aa_apply_setfile(&aa,0,0,map)==0);
 assert(is_hw_isp_apply_setfile(&isp,0,0,map)==0);
 assert(is_hw_isp_apply_setfile(&isp,0,0,8)==0);
 assert(!applied && !created && !loaded && !got);
 assert(selected(&out,0)==-EINVAL);
 assert(is_hw_mcsc_apply_setfile(&out,0,0,map)==-EINVAL);
 puts("no setfile: MCSC -EINVAL, no DDK apply or calibration");
 f->version=SETFILE_V3; f->using_count=1;
 f->table[0].addr=(ulong)&raw;f->table[0].size=sizeof raw;
 assert(!is_hw_mcsc_load_setfile(&out,0,map));
 assert(selected(&out,0)==-EINVAL);
 assert(!is_hw_mcsc_apply_setfile(&out,0,0,map) && !selected(&out,0));
 assert(!memcmp(m.cur_setfile[1][0],&raw,972));
 assert(!is_hw_3aa_apply_setfile(&aa,0,0,map));
 assert(!is_hw_isp_apply_setfile(&isp,0,0,map));
 assert(!applied && !loaded && !got);
 puts("MCSC only: selected, no DDK apply or calibration");
 aa.setfile[1].using_count=1;
 assert(is_hw_3aa_apply_setfile(&aa,0,0,map)==-EINVAL);
 struct mem mem={{0,123}};struct support support={&mem};a.lib_support=&support;
 a.lib[0].tune_count=1;
 assert(!is_hw_3aa_apply_setfile(&aa,0,0,map) && applied==1 && loaded==1 && got==1);
 puts("mock populated 3AA: apply=1 load_cal=1 get_cal=1");
}
'''
raw=P('/tmp/e850-mcsc-profile-nkYNPSUd/output.mcsc').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='d4b27e5fd984c93751093d65dd04809846b237bdc07b937552cd8c5781cd4a79'
with tempfile.TemporaryDirectory() as tmp:
 for cc,args,run in [('gcc',['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'],[]),('aarch64-linux-gnu-gcc',[],['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'])]:
  exe=tmp+'/test'
  sp.run([cc,'-Werror','-O2','-x','c',*args,'-o',exe,'-'],input=code.encode(),check=True)
  sp.run(run+[exe],input=raw,check=True,timeout=8)
PY
```

### 두 선택 번호의 상호 복원

WSL Ubuntu · SHA256 `0a329ba06a6580160423f86a1b68b455fef5861471428780d39058056932739b`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import collections,hashlib,struct,subprocess as sp
repo='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
def get(sensor,h):
 b=sp.check_output(['git','-C',repo,'show',ref+'setfile_'+sensor+'.bin'])
 assert hashlib.sha256(b).hexdigest()==h
 rows=struct.unpack_from('<70I',b,28)
 items=[b[920+o:920+o+n] for o,n in struct.iter_unpack('<II',b[880:920])]
 assert list(map(len,items))==[327440,327440,972,60,60]
 return rows,items
a,x=get('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26')
b,y=get('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')
print('pair counts',collections.Counter(zip(a,b)))
def classify(row):
 p,q,r,s=row
 if p==q==r==s:return 'same'
 if p==q and r==s:return 'sensor'
 if p==r and q==s:return 'index'
 return 'mixed'
for n in (1,2,4,16,80):
 parts=[tuple(t[i:i+n] for t in (x[0],x[1],y[0],y[1])) for i in range(0,len(x[0]),n)]
 classes=list(map(classify,parts))
 print(n,collections.Counter(classes))
 if n==4:
  conflict=[r for r,c in zip(parts,classes) if c=='mixed']
  print('mixed unequal sensor deltas',sum(1 for p,q,r,s in conflict if (int.from_bytes(p,'little')-int.from_bytes(r,'little'))!=(int.from_bytes(q,'little')-int.from_bytes(s,'little'))))
  for i,j in ((0,1),(2,3),(0,2),(1,3)):
   train=[c[i]!=c[j] for c in parts]
   test=[c[i^3]!=c[j^3] for c in parts]
   print('mask',i,j,'miss',sum(not v and w for v,w in zip(train,test)),'extra',sum(v and not w for v,w in zip(train,test)))
  for sample,other,name in [(x,y,'4h5yc'),(y,x,'5e9')]:
   for i in (0,1):
    j=1-i
    transplanted=b''.join(other[j][k:k+4] if sample[j][k:k+4]!=other[j][k:k+4] else sample[i][k:k+4] for k in range(0,327440,4))
    wrong=sum(transplanted[k:k+4]!=other[i][k:k+4] for k in range(0,327440,4))
    assert wrong
    print('held-out',name,'-> other',i,'wrong words',wrong)
PY
```

### 카메라 제어 구조 필드 대조

WSL Ubuntu · SHA256 `ae6c9770d76ef436de2aa0756f83129aab80cc3a70db00a489d0716f70948061`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import shlex,subprocess as sp,tempfile,hashlib
w=P('/tmp/e850-frame-ctrl-FAWo1iTb/ov5647-xchoe938/drivers/media/platform/exynos/camera')
m=w/'sensor/module_framework'
d=P(tempfile.mkdtemp(prefix='e850-ae-abi-'))
print(d)
n=P('/tmp/e850-ov-abi-cBTys0Tg')
def verify(p,h):
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
verify(n/'fimc-is-metadata_exynos3830.h','4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b')
verify(m/'is-interface-sensor.c','39488845473befb83186fafa28716dad9a8ef82f034110c4337223967eba7e4d')
verify(w/'vendor/default/v8_20_0/is-metadata-vendor.h','f25f15a8ab0edb67523917fc36c105636542369b81192dedae8df8ab2b36f12c')
cmd=shlex.split((m/'.is-interface-sensor.o.cmd').read_text().splitlines()[0].split(' := ')[1])
assert cmd[0]=='clang' and cmd[1].startswith('-Wp,-MMD,') and cmd[-4:]==['-c','-o',str(m/'is-interface-sensor.o'),str(m/'is-interface-sensor.c')]
args=cmd[2:-4]
assert not any(x.startswith(('-Wp,','-o','-MD','-MF','-save-temps','-Xclang','-load','@')) for x in args)
fields=['shot.'+s+'.tonemap.'+n for s in ('ctl','dm') for n in ('curveBlue','curveGreen','curveRed','mode')]
enums=['TONEMAP_MODE_CONTRAST_CURVE']
terms=['__builtin_offsetof(struct camera2_shot_ext,'+x+')' for x in fields]+enums
c='#include "e850-isp-frame.c"\n#include <stdio.h>\nint main(void){\n'+''.join('printf("%u ",(unsigned)'+x+');\n' for x in terms)+'}\n'
sp.run(['aarch64-linux-gnu-gcc','-Itools/desktop','-I'+str(n),'-Wall','-Wextra','-Werror','-x','c','-','-o',d/'n23'],input=c.encode(),check=True)
v=sp.check_output(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',d/'n23']).decode().split()
print(v,flush=True)
assert len(v)==len(terms)
c='#include "'+cmd[-1]+'"\n'+''.join('_Static_assert('+k+'=='+x+',"abi");\n' for k,x in zip(terms,v))
sp.run([P.home()/'soc-project/toolchains/clang-r450784e/bin/clang',*args,'-fsyntax-only','-x','c','-'],cwd=w.parents[4]/'build',input=c.encode(),check=True)
print('KERNEL_N23_OK',len(v))
PY
```

### 센서 밝기 곡선 생성과 요청·회신

WSL Ubuntu · SHA256 `d4eb5130c1b37a8c3af41c05e8a5d9a221e0689f27dba63eacb30f4d65e10b12`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import os,runpy,hashlib,struct,json,tempfile,subprocess as sp,bisect
os.umask(0o077)
d=P(tempfile.mkdtemp(prefix='e850-ov-curve-'))
print(d,flush=True)
p=P('/tmp/e850-color-bVjudNUM/ov5647.json')
h=P('/tmp/e850-ov-abi-cBTys0Tg')
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((h/'fimc-is-metadata_exynos3830.h').read_bytes())=='4f272d2b6c75e6a597eb8fae89e4a89ebf6fcd25b56e0632d93c26a4b49df94b'
assert sha((p.parent/'ExynosCameraMetadataConverter.cpp').read_bytes())=='dfa825a1046c7b7d13abfcea733cf99f462227428f2332f90beb521babd65968'
profile=runpy.run_path('tools/desktop/e850_ov5647_color.py')
raw=bytes(profile['reference_tonemap'](p))
assert len(raw)==256
bad=d/'changed.json'
bad.write_bytes(p.read_bytes()+b' ')
try:profile['reference_tonemap'](bad)
except ValueError:pass
else:raise AssertionError
curve=next(a['rpi.contrast']['gamma_curve'] for a in json.loads(p.read_bytes())['algorithms'] if 'rpi.contrast' in a)
new=[v*65535 for v in struct.unpack('<64f',raw)]
print('removed',set(zip(curve[::2],curve[1::2]))-set(zip(map(round,new[::2]),map(round,new[1::2]))))
def values(a):
 xs=a[::2];ys=a[1::2]
 for x in range(65536):
  i=min(len(xs)-2,bisect.bisect_right(xs,x)-1)
  yield ys[i]+(ys[i+1]-ys[i])*(x-xs[i])/(xs[i+1]-xs[i])
err=max(abs(x-y) for x,y in zip(values(curve),values(new)))
assert err<.01
print('maximum code error',err)
code=r'''
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "e850-isp-frame.c"
int main(void){
 struct e850_tonemap curve;
 struct e850_color color;
 assert(fread(&curve,sizeof curve,1,stdin)==1 && fread(&color,sizeof color,1,stdin)==1);
 static _Alignas(8) unsigned char data[E850_META];
 Shot *s=(void*)data;
 s->shot.ctl.aa.aeTargetFpsRange[0]=s->shot.ctl.aa.aeTargetFpsRange[1]=60;
 assert(!e850_31s(s,sizeof data,1,V4L2_PIX_FMT_SBGGR12));
 assert(!e850_set_color(s,sizeof data,&color));
 assert(!e850_set_tonemap(s,sizeof data,1,&curve));
 assert(!e850_validate_31s(s,sizeof data,1));
 assert(!memcmp(color.gains,s->shot.ctl.color.gains,16));
 struct camera2_tonemap_ctl *t=&s->shot.ctl.tonemap;
 assert(t->mode==1 && !memcmp(t->curveRed,curve.xy,256) && !memcmp(t->curveBlue,curve.xy,256) && !memcmp(t->curveGreen,curve.xy,256));
 unsigned char before[E850_META];memcpy(before,data,sizeof data);
 for(unsigned i=0;i<64;i++){
  struct e850_tonemap b=curve;b.xy[i]=NAN;
  assert(e850_set_tonemap(s,sizeof data,1,&b)==-ERANGE && !memcmp(data,before,sizeof data));
 }
 assert(e850_set_tonemap(s,sizeof data,2,&curve)==-EPROTO);
 struct e850_tonemap bad=curve;bad.xy[2]=0;
 assert(e850_set_tonemap(s,sizeof data,1,&bad)==-ERANGE);
 bad=curve;bad.xy[63]=.9f;
 assert(e850_set_tonemap(s,sizeof data,1,&bad)==-ERANGE);
 assert(!memcmp(data,before,sizeof data));
 assert(fwrite(t,1,sizeof(*t),stdout)==sizeof(*t));
 assert(e850_check_tonemap(s,sizeof data,1,5,&curve)==-EBADMSG);
 s->shot.dm.request.frameCount=5;
 assert(e850_check_tonemap(s,sizeof data,1,5,&curve)==-ENODATA);
 struct camera2_tonemap_dm *r=&s->shot.dm.tonemap;r->mode=t->mode;
 float *channels[]={r->curveRed,r->curveGreen,r->curveBlue};
 for(int i=0;i<3;i++)memcpy(channels[i],curve.xy,256);
 assert(!e850_check_tonemap(s,sizeof data,1,5,&curve));
 for(int i=0;i<3;i++){
  channels[i][9]=0;
  assert(e850_check_tonemap(s,sizeof data,1,5,&curve)==-ERANGE);
  channels[i][9]=curve.xy[9];
 }
}
'''
results=[]
for cc,args,run in [('gcc',['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'],[]),('aarch64-linux-gnu-gcc',[],['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'])]:
 exe=d/cc
 sp.run([cc,'-Itools/desktop','-I'+str(h),'-Wall','-Wextra','-Werror','-O2','-x','c',*args,'-o',exe,'-'],input=code.encode(),check=True)
 for k in (3000,4700,6500):
  ctl=sp.check_output(run+[exe],input=raw+bytes(profile['reference_color'](p,k)),timeout=8)
  assert ctl[:768]==raw*3 and struct.unpack_from('<I',ctl,772)==(1,)
  results.append(ctl)
assert len(set(results))==1
q=d/'ov5647-n23.tonemap'
q.write_bytes(ctl)
print('N23 6 cases, 72 negative checks per case',len(ctl),sha(q.read_bytes()))
PY
```

### 기존 센서 블록의 곡선 형식 대조

WSL Ubuntu · SHA256 `67b2a4dbe8523ddc6b5c018916f3e9913186a1a9143adf692b777979003678f9`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import collections,hashlib,struct,subprocess as sp
repo='/tmp/e850-reference-3vsi871c/device_samsung_erd850'
ref='b15a82a94da414496f2ff2d283e368f9d4c008bd:firmware/camera/'
def get(sensor,h):
 b=sp.check_output(['git','-C',repo,'show',ref+'setfile_'+sensor+'.bin'])
 assert hashlib.sha256(b).hexdigest()==h
 rows=struct.unpack_from('<70I',b,28)
 items=[b[920+o:920+o+n] for o,n in struct.iter_unpack('<II',b[880:920])]
 assert list(map(len,items))==[327440,327440,972,60,60]
 return rows,items
a,x=get('4h5yc','9427d5eaab95ee22898f535069f1b10fa3006f072f0eec313be965c949539f26')
b,y=get('5e9','cc0a4868315151bf0f42a5501a5a4812289afe58c9ed3812357db96be980fd0a')
import re,math
block=P('/tmp/e850-ov-curve-0rislr1f/ov5647-n23.tonemap').read_bytes()
assert len(block)==784 and hashlib.sha256(block).hexdigest()=='282388e2f10094c507ebe0554472e9e01ecd2aadcc0a4a65b14a3376a1badaef'
fast=struct.pack('<4f',0,0,1,1)*16
def locate(data,reference=False):
 hits=[]
 for m in re.finditer(re.escape(struct.pack('<f',1.0)),data):
  i=m.start()-248
  if i<0 or i+256>len(data):continue
  v=struct.unpack_from('<64f',data,i)
  if v[0]!=0 or not all(0<=x<=1 for x in v):continue
  if not all(v[j]<v[j+2] for j in range(0,62,2)):continue
  if reference and (v[1]!=0 or v[-1]!=1 or not all(v[j]<=v[j+2] for j in range(1,63,2))):continue
  hits.append(i)
 return hits
for off in range(4):
 src=bytes([123])*off+block
 assert locate(src)==[off+n for n in (0,4,256,260,512,516)]
 assert locate(src,True)==[off,off+256,off+512] and not locate(src[:off+255])
assert not locate(fast) and not locate(bytes(256))
for name,entries in [('4h5yc',x),('5e9',y)]:
 for i,buf in enumerate(entries[:2]):
  found=locate(buf)
  print(name,i,'curves',len(found),'triples',sum(j+256 in found and j+512 in found for j in found),'FAST',buf.count(fast),'strict',len(locate(buf,True)))
PY
```

### 조립기 거부와 ARM64 결과 보존

WSL Ubuntu · SHA256 `eb8cab74499458499786e0cd7a81c07804104a5a65c1c992168fcb49d3c03c93`

```bash
python3 -I - <<'PY'
from pathlib import Path as P
import hashlib,subprocess as sp,tempfile,struct,os
os.umask(0o077)
source=P('docs/archive/20261216-isp-pack_KO.md').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(source)=='d7064612d7d63136938836f46c3c2436e8c498ba56602f4e23f15a9348e7c51a'
s=source.decode()
code=s[s.index('def pack(maps,blocks,tail):'):s.index('maps=[[0]')]
exec(compile(code,'pack','exec'))
t=P('/tmp/e850-ov-curve-0rislr1f/ov5647-n23.tonemap').read_bytes()
m=P('/tmp/e850-mcsc-profile-nkYNPSUd/output.mcsc').read_bytes()
assert sha(m)=='d4b27e5fd984c93751093d65dd04809846b237bdc07b937552cd8c5781cd4a79'
assert sha(t)=='282388e2f10094c507ebe0554472e9e01ecd2aadcc0a4a65b14a3376a1badaef'
for invalid in ([b'',b'',m,b'',b''],[t,t,m,b'',b''],[m,m,m,b'',b'']):
 try:pack([[0]*70 for i in range(3)],invalid,bytes(64))
 except ValueError:continue
 raise AssertionError
print('V3 example: all 3 incomplete inputs rejected')
p=P('tools/desktop')
d=P(tempfile.mkdtemp(prefix='e850-inactive-tonemap-',dir=P.home()/'.local/share/e850-evidence'))
print(d.name)
out=d/'libe850-frame.so'
sp.run(['aarch64-linux-gnu-gcc','-shared','-fPIC','-Werror','-Wall','-Wextra','-O2','-Wl,-z,defs,-z,relro,-z,now','-I/tmp/e850-ov-abi-cBTys0Tg',p/'e850-isp-frame.c',p/'e850-isp-session.c',p/'e850-nv12.c','-o',out],check=True)
nm=sp.check_output(['aarch64-linux-gnu-nm','-D',out]).decode()
for export in ('e850_set_tonemap','e850_check_tonemap','e850_collect_one','e850_set_color'):
 assert ' T '+export+'\n' in nm
for name,data in [('ov5647-n23.tonemap',t),('output.mcsc',m)]:
 f=d/name
 with f.open('xb') as fh:fh.write(data)
 assert f.read_bytes()==data
for f in sorted(d.iterdir()):print(f.name,f.stat().st_size,sha(f.read_bytes()))
PY
```

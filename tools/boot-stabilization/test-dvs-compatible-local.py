#!/usr/bin/env python3
"""Local actual source replay and mock C/ABI/guard tests; no kernel build."""
import ast, importlib.util, pathlib, re, subprocess, tempfile
p=pathlib.Path(__file__).with_name('e850-build-dvs-compatible.py')
s=importlib.util.spec_from_file_location('dvs',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
raw=p.with_name(m.PRIOR).read_bytes()
files,manifest=m.evidence(raw);out=m.transforms(files,manifest)
assert len(out)==11 and 'is-video-ssvc0.c' not in out
def reject(fn):
    try:fn()
    except (RuntimeError,KeyError):return
    raise AssertionError('Expected rejection')
reject(lambda:m.evidence(raw+b'x'))
bad=dict(files);bad['dvs/is-core.c']+=b'x';reject(lambda:m.transforms(bad,manifest))
reject(lambda:m.once(b'x',b'y',b'z'))
reject(lambda:m.merge(b'line\n',b'one\n',b'two\n'))
for path in ('../bad','/abs','a/../b'):reject(lambda:m.relpath(path))
for n,b in out.items():
    if n.endswith(('.c','.h')):
        subprocess.run(['gcc','-fpreprocessed','-E','-x','c','-'],input=b.replace(b'\\\n',b''),stdout=subprocess.DEVNULL,check=True)
source=out['is-device-sensor_v2.c'].decode()
start=source.index('bool e850_raw_sensor_only(');end=source.index('\n}\n',start)+3
fn=source[start:end]
h=r"""#include <stdbool.h>
#include <assert.h>
#define SENSOR_NAME_OV5647 219
#define SENSOR_NAME_S5KRC1S 42
#define GROUP_ID_MAX 32
#define IS_DEVICE_SENSOR 0
#define IS_GROUP_OPEN 1
#define test_bit(n,p) (!!(*(p)&(1UL<<(n))))
struct is_device_sensor;
struct dev {struct is_device_sensor *sensor;};
struct is_group {unsigned id,device_type;struct is_group *head,*tail,*child;struct dev *device;unsigned long state;};
struct is_device_sensor {unsigned sensor_id;void *ischain;struct is_group group_sensor;};
"""
main=r"""
int main(void){
 struct is_device_sensor s={0};struct dev d={&s};struct is_group *g=&s.group_sensor;
 g->id=1;g->device_type=IS_DEVICE_SENSOR;g->head=g->tail=g;g->device=&d;g->state=2;
 s.sensor_id=219;assert(e850_raw_sensor_only(&s));s.sensor_id=42;assert(e850_raw_sensor_only(&s));
 assert(!e850_raw_sensor_only(0));s.sensor_id=43;assert(!e850_raw_sensor_only(&s));
 s.sensor_id=42;s.ischain=&s;assert(!e850_raw_sensor_only(&s));s.ischain=0;
 g->id=32;assert(!e850_raw_sensor_only(&s));g->id=1;g->child=g;assert(!e850_raw_sensor_only(&s));g->child=0;
 g->tail=0;assert(!e850_raw_sensor_only(&s));g->tail=g;g->state=0;assert(!e850_raw_sensor_only(&s));g->state=2;
 d.sensor=0;assert(!e850_raw_sensor_only(&s));d.sensor=&s;g->device_type=1;assert(!e850_raw_sensor_only(&s));return 0;
}
"""
# Extract and compile exact new AE dispatch condition; no invented control callbacks.
peri=out['sensor/module_framework/is-device-sensor-peri.c'].decode()
a=peri.index('if (e850_raw_sensor_only(device) && cis->id == device->sensor_id')
b=peri.index(' {',a)
cond=peri[a+4:b-1]
ae=r"""
#define EXPOSURE_GAIN_COUNT_INVALID 0
struct ops {void *cis_mode_change,*cis_stream_on,*cis_adjust_frame_duration,*cis_set_frame_duration,*cis_set_exposure_time,*cis_set_analog_gain,*cis_set_digital_gain;};
struct cis {unsigned id,exp_gain_cnt;struct ops *cis_ops;};
struct peri {struct cis cis;};
static bool owned(struct is_device_sensor *device,struct cis *cis,struct peri *sensor_peri){return """+cond+r""";}
static void ae_test(void){
 struct is_device_sensor s={0};struct dev d={&s};struct is_group *g=&s.group_sensor;
 g->id=1;g->device_type=IS_DEVICE_SENSOR;g->head=g->tail=g;g->device=&d;g->state=2;
 struct ops o={0};o.cis_mode_change=&s;o.cis_stream_on=&s;
 struct peri p={0};struct cis *c=&p.cis;c->cis_ops=&o;
 s.sensor_id=c->id=42;assert(owned(&s,c,&p));
 s.sensor_id=c->id=219;assert(owned(&s,c,&p));
 c->id=42;assert(!owned(&s,c,&p));s.sensor_id=42;
 struct cis other=*c;assert(!owned(&s,&other,&p));
 c->exp_gain_cnt=1;assert(!owned(&s,c,&p));c->exp_gain_cnt=0;
 c->cis_ops=0;assert(!owned(&s,c,&p));c->cis_ops=&o;
 o.cis_stream_on=0;assert(!owned(&s,c,&p));o.cis_stream_on=&s;
 o.cis_set_exposure_time=&s;assert(!owned(&s,c,&p));o.cis_set_exposure_time=0;
 o.cis_set_analog_gain=&s;assert(!owned(&s,c,&p));o.cis_set_analog_gain=0;
 o.cis_set_digital_gain=&s;assert(!owned(&s,c,&p));o.cis_set_digital_gain=0;
 s.ischain=&s;assert(!owned(&s,c,&p));
}
"""
with tempfile.TemporaryDirectory() as t:
    f=pathlib.Path(t)/'test.c';exe=f.with_name('test')
    f.write_text(h+fn+ae+main.replace('int main(void){','int main(void){ae_test();'))
    subprocess.run(['gcc','-Wall','-Werror',str(f),'-o',str(exe)],check=True);subprocess.run([str(exe)],check=True)
base=b'CONFIG_X=y\n# CONFIG_CAMERA_CIS_S5KRC1S_OBJ is not set\n'
cfg=b'CONFIG_X=y\nCONFIG_CAMERA_CIS_S5KRC1S_OBJ=m\n'
m.check_config(base,cfg)
reject(lambda:m.check_config(base,cfg.replace(b'CONFIG_X=y',b'CONFIG_X=m')))
reject(lambda:m.check_config(base,cfg.replace(b'=m',b'=y')))
sym=b''.join(f'0x{i+1:08x}\tcam{i}\tdrivers/media/platform/exynos/camera/fimc-is\tEXPORT_SYMBOL_GPL\n'.encode() for i in range(52))+b'0x000000aa\tmodule_layout\tvmlinux\tEXPORT_SYMBOL\n'
rows,ex,filtered=m.split_symvers(sym)
assert filtered==b'0x000000aa\tmodule_layout\tvmlinux\tEXPORT_SYMBOL\n'
newsym=sym[:len(sym)-len(filtered)]
m.check_exports(newsym,ex)
reject(lambda:m.check_exports(newsym.replace(b'0x00000001',b'0x000000ff'),ex))
reject(lambda:m.check_exports(newsym.replace(b'/fimc-is',b'/wrong'),ex))
d=m.imports(b'0x000000aa module_layout\n0x00000001 cam0\n');m.verify_imports(d,rows,2)
reject(lambda:m.verify_imports(dict(d,cam0=2),rows,2))
reject(lambda:m.imports(b'0x00000001 cam0\n'))
reject(lambda:m.imports(b'0x000000aa module_layout\n0x000000aa module_layout\n'))
tree=ast.parse(p.read_text());compile(tree,str(p),'exec')
main_node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='main')
assert sum(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='build' for x in ast.walk(main_node))==3
print('LOCAL PASS: actual 123 inner manifest members; 11 reviewed transforms; 10 full-source lexical preprocess checks; actual C topology and AE predicates 4 positive/18 negative; archive/merge/path/config/export/import guard negatives; 3 scoped build calls. Actual kernel/WSL/board NOT RUN.')

#!/usr/bin/env python3
import importlib.util, pathlib, zipfile, subprocess, tempfile, hashlib
P=pathlib.Path('/mnt/data'); D=P/'e850-inputs'
spec=importlib.util.spec_from_file_location('candidate',P/'e850-build-camera-exposure.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
k=m.evidence((P/m.ZIP).read_bytes())
with zipfile.ZipFile(D/m.CLOSURE) as z:peri=z.read('source/'+m.PERI)
with zipfile.ZipFile(D/m.ARCH) as z:cis=z.read('source/'+str(m.CAM/m.CIS))
new=m.transform(peri,cis);assert new!=peri and new.decode().replace(m.REPLACEMENT,m.ANCHOR,1)==peri.decode()
for a,b in ((peri+b' ',cis),(peri,cis+b' '),(peri.replace(m.ANCHOR.encode(),b'wrong'),cis)):
    try:m.transform(a,b)
    except RuntimeError:pass
    else:raise AssertionError('mutated source accepted')
assert b'invalid exp_gain_count(0)' in k
# Exact replacement C dispatch with minimal mock structs; not kernel ABI test.
code=r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#define SENSOR_NAME_OV5647 219
#define EXPOSURE_GAIN_COUNT_INVALID 0
struct is_device_sensor { bool raw; };
struct ops { int cis_mode_change,cis_stream_on,cis_adjust_frame_duration,cis_set_frame_duration,cis_set_exposure_time,cis_set_analog_gain,cis_set_digital_gain; };
struct is_cis { int id,exp_gain_cnt; struct ops *cis_ops; };
struct peri { struct is_cis cis; };
static int delegated,handled;
static bool e850_raw_sensor_only(struct is_device_sensor *d) {return d->raw;}
static void is_sensor_setting_mode_change(struct peri *p){(void)p;delegated++;}
#define minfo(...) handled++
static void test(struct is_device_sensor *device,struct is_cis *cis,struct peri *sensor_peri){
'''+m.REPLACEMENT+r'''
}
int main(void){
struct ops base={.cis_mode_change=1,.cis_stream_on=1};
struct ops o=base; struct peri p={.cis={219,0,&o}}; struct is_device_sensor d={true}; struct is_cis *c=&p.cis;
test(&d,c,&p);assert(handled==1&&delegated==0);
for(int i=0;i<10;i++){
 o=base;p.cis=(struct is_cis){219,0,&o};d.raw=true;
 switch(i){case 0:d.raw=false;break;case 1:p.cis.id=1;break;case 2:p.cis.exp_gain_cnt=1;break;case 3:p.cis.cis_ops=NULL;break;case 4:o.cis_mode_change=0;break;case 5:o.cis_stream_on=0;break;case 6:o.cis_adjust_frame_duration=1;break;case 7:o.cis_set_frame_duration=1;break;case 8:o.cis_set_exposure_time=1;break;case 9:o.cis_set_analog_gain=1;break;}
 test(&d,c,&p);assert(handled==1&&delegated==i+1);
}
o=base;o.cis_set_digital_gain=1;p.cis=(struct is_cis){219,0,&o};test(&d,c,&p);assert(delegated==11);
o=base;p.cis=(struct is_cis){219,0,&o};struct is_cis other=p.cis;test(&d,&other,&p);assert(delegated==12&&handled==1);
return 0;}
'''
with tempfile.TemporaryDirectory() as d:
    d=pathlib.Path(d);(d/'test.c').write_text(code);subprocess.run(['gcc','-Wall','-Wextra','-Werror',str(d/'test.c'),'-o',str(d/'test')],check=True);subprocess.run([str(d/'test')],check=True)
    (d/'source.c').write_bytes(new);subprocess.run(['gcc','-fpreprocessed','-E',str(d/'source.c'),'-o',str(d/'source.i')],check=True,stdout=subprocess.DEVNULL)
print('PASS actual result and exact source, 3 negative source mutations, 13 C dispatch cases, full transformed C lexical preprocessing; new kernel/WSL/target NOT RUN',hashlib.sha256(new).hexdigest())

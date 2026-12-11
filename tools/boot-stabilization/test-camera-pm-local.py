import importlib.util, pathlib, subprocess, tempfile, zipfile, hashlib, re
P=pathlib.Path('/mnt/data'); base=P/'e850-inputs'
spec=importlib.util.spec_from_file_location('pm',P/'e850-build-camera-pm.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
raw=(P/m.ZIP).read_bytes();k=m.evidence(raw)
with zipfile.ZipFile(base/'e850-r3-integration-20261209-134150-bf2663.zip') as z:
 s=z.read('source/drivers/media/platform/exynos/camera/is-device-sensor_v2.c')
new=m.transform(s)
def func(b):
 a=b.index(b'int is_sensor_runtime_suspend(struct device *dev)\n{');return b[a:b.index(b'\n}',a)+2].decode()
old=func(s);f=func(new)
assert m.sha(old.encode())==m.FUNCTION_SHA
for damaged in (raw[:-1],raw+b'x'):
 try:m.evidence(damaged)
 except RuntimeError:pass
 else:raise AssertionError('mutated evidence accepted')
for damaged in (s.replace(b'int is_sensor_runtime_suspend(struct device *dev)\n{',b'int wrong(struct device *dev)\n{'),s.replace(b'ret = is_sensor_runtime_suspend_pre(dev);',b'ret = 0;')):
 try:m.transform(damaged)
 except RuntimeError:pass
 else:raise AssertionError('mutated source accepted')
# Exact reviewed function (not whole driver) under isolated PM state mocks.
mock=r'''
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>
#include <assert.h>
struct device{int x;};struct platform_device{int x;};struct is_module_enum{int x;};struct v4l2_subdev{int x;};struct pdata{int scenario;};
struct is_device_sensor{int device_id;struct pdata *pdata;struct v4l2_subdev *subdev_module,*subdev_csi;unsigned long state;};
enum{IS_SENSOR_S_INPUT,IS_SENSOR_S_CONFIG,IS_SENSOR_GPIO_ON,IS_SENSOR_FRONT_START,IS_SENSOR_BACK_START,IS_SENSOR_STAND_ALONE,IS_SENSOR_ICLK_ON};
#define SENSOR_SCENARIO_NORMAL 0
#define test_bit(n,p) (!!(*(p)&(1UL<<(n))))
#define err(...) ((void)0)
#define merr(...) ((void)0)
#define mwarn(...) ((void)0)
#define minfo(...) ((void)0)
static int pre_rc,csi_rc,off_rc,off_calls,g_calls,gpio_calls,unreg_calls;
static struct pdata pd;static struct v4l2_subdev sd;static struct is_device_sensor sensor;
static struct platform_device *to_platform_device(struct device *dev){return (struct platform_device*)dev;}
static int is_sensor_g_device(struct platform_device *p,struct is_device_sensor **out){*out=&sensor;return 0;}
static int is_sensor_runtime_suspend_pre(struct device *p){return pre_rc;}
#define v4l2_subdev_call(...) (csi_rc)
static int is_sensor_g_module(struct is_device_sensor *d,struct is_module_enum **m){g_calls++;return d->subdev_module?0:-EINVAL;}
static int is_sensor_gpio_off(struct is_device_sensor *d){gpio_calls++;return 0;}
static int is_sensor_iclk_off(struct is_device_sensor *d){off_calls++;if(!off_rc)d->state&=~(1UL<<IS_SENSOR_ICLK_ON);return off_rc;}
static void v4l2_device_unregister_subdev(struct v4l2_subdev *sd){unreg_calls++;}
static void reset(void){sensor=(struct is_device_sensor){.device_id=1,.pdata=&pd,.subdev_csi=&sd,.state=1UL<<IS_SENSOR_ICLK_ON};pd.scenario=0;pre_rc=csi_rc=off_rc=off_calls=g_calls=gpio_calls=unreg_calls=0;}
'''
main=r'''
int main(void){struct device d;
 reset();assert(old_suspend(&d)==0 && g_calls==1 && off_calls==0 && test_bit(IS_SENSOR_ICLK_ON,&sensor.state));
 reset();assert(is_sensor_runtime_suspend(&d)==0 && g_calls==0 && off_calls==1 && !test_bit(IS_SENSOR_ICLK_ON,&sensor.state));
 reset();sensor.state=0;assert(is_sensor_runtime_suspend(&d)==0 && off_calls==0 && g_calls==0);
 reset();pre_rc=-EIO;assert(is_sensor_runtime_suspend(&d)==-EIO && off_calls==0);
 reset();csi_rc=-EINVAL;assert(is_sensor_runtime_suspend(&d)==-EINVAL && off_calls==0);
 reset();off_rc=-EIO;assert(is_sensor_runtime_suspend(&d)==-EIO && off_calls==1 && test_bit(IS_SENSOR_ICLK_ON,&sensor.state));
 reset();sensor.subdev_module=&sd;assert(is_sensor_runtime_suspend(&d)==0 && g_calls==1 && gpio_calls==1 && off_calls==1 && unreg_calls==1);
 for(int n=0;n<=IS_SENSOR_STAND_ALONE;n++){reset();sensor.state|=1UL<<n;assert(is_sensor_runtime_suspend(&d)==0 && g_calls==1 && off_calls==0);}
 reset();sensor.device_id=2;assert(is_sensor_runtime_suspend(&d)==0 && g_calls==1 && off_calls==0);
 reset();pd.scenario=1;assert(is_sensor_runtime_suspend(&d)==0 && g_calls==1 && off_calls==0);
 return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d);(p/'pm.c').write_text(mock+old.replace('int is_sensor_runtime_suspend(', 'int old_suspend(',1)+'\n'+f+'\n'+main)
 subprocess.run(['gcc','-std=gnu11','-Werror=implicit-function-declaration','-o',str(p/'pm'),str(p/'pm.c')],check=True);subprocess.run([str(p/'pm')],check=True)
 # Entire modified source lexical/preprocessor token check (includes not expanded).
 (p/'sensor.c').write_bytes(new);subprocess.run(['gcc','-fpreprocessed','-E',str(p/'sensor.c'),'-o','/dev/null'],check=True)
print('ACTUAL_ARCHIVE_AND_SOURCE_TRANSFORM_PASS; 4 mutation negatives; exact old/fixed suspend C mock 15 cases PASS; full kernel build, secure/QoS branches, actual WSL/board NOT RUN')

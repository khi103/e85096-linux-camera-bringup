#!/usr/bin/env python3
"""Replay actual private archives and compile extracted changed functions with mocks."""
import ast
import importlib.util
from pathlib import Path
import subprocess
import tempfile

base=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('candidate',base/'e850-build-wlbt-lifecycle.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
old,core=m.sources(m.exact(base/m.PREVIOUS,m.PREVIOUS_SHA),m.exact(base/m.CORE,m.CORE_SHA))
new=m.transform(old)
assert {n:m.sha(v) for n,v in new.items()}==m.OUTPUT_SHA
assert sum(v!=old[n] for n,v in new.items())==4
assert new[m.BT+'scsc_shm.h']==old[m.BT+'scsc_shm.h']
bluez=new[m.BT+'scsc_bluez.c'].decode();mod=new[m.BT+'scsc_bt_module.c'].decode();shm=new[m.BT+'scsc_shm.c'].decode()

def between(text,a,b):return text[text.index(a):text.index(b,text.index(a)+len(a))]
helpers=between(bluez,'void slsi_bt_quiesce_io(void)\n{','static void slsi_bt_fs_read_func(')
open_close=between(bluez,'static int slsi_bt_open(','static int slsi_bt_flush(')
fail=between(bluez,'void slsi_bt_notify_failure(void)\n{','void slsi_bt_notify_remove(void)\n{')
request=between(bluez,'static int bluez_request(','static int slsi_bt_power_control_set_param_cb(')
claim=between(mod,'static int scsc_bt_h4_open(','static int scsc_bt_h4_release(')
# Exact changed helper bodies in a host C harness, not a kernel or scheduling test.
mock=r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>
#include <errno.h>
#include <fcntl.h>
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x,v) ((x)=(v))
#define SCSC_TAG_INFO(...) ((void)0)
#define BT_COMMON 0
#define INIT_WORK(w,f) ((void)(w))
struct work_struct {int dummy;};
struct hci_dev {int dummy;};
struct device {int dummy;};
struct inode {int dummy;};
struct file {int f_flags;};
struct workqueue_struct {int dummy;};
struct file_operations {int (*open)(struct inode*,struct file*);int (*release)(struct inode*,struct file*);};
static struct work_struct lifecycle_work,read_work;
static struct file s_file;
static char receive_buffer[1024];
static int bluez_state_lock,bluez_io_lock;
static bool terminate_read,io_online,transport_failed,requested,bluez_live,registered;
static unsigned long state_generation,registered_generation;
static struct hci_dev controller,*hdev=&controller;
static struct device parent,*dev_ref=&parent;
static struct workqueue_struct queue,*wq;
static unsigned scheduled,rx,tx,opened,released,cancelled,destroyed;
static int inject_failure,inject_open_error;
static void mutex_lock(int *p){assert(!*p); if(p==&bluez_io_lock)assert(!bluez_state_lock);*p=1;}
static void mutex_unlock(int *p){assert(*p);*p=0;}
static void schedule_work(struct work_struct *p){(void)p;assert(bluez_state_lock);scheduled++;}
static ssize_t scsc_bt_shm_h4_kernel_read(struct file*f,char*b,size_t n){(void)f;(void)b;(void)n;assert(bluez_io_lock&&!bluez_state_lock);rx++;return 7;}
static ssize_t scsc_bt_shm_h4_kernel_write(const char*b,size_t n){(void)b;assert(bluez_io_lock&&!bluez_state_lock);tx++;return n;}
static struct workqueue_struct *create_singlethread_workqueue(const char*s){(void)s;assert(!bluez_state_lock&&!bluez_io_lock);return &queue;}
static void destroy_workqueue(struct workqueue_struct *p){assert(p==&queue&&!bluez_state_lock&&!bluez_io_lock);destroyed++;}
static void queue_work(struct workqueue_struct*p,struct work_struct*w){assert(p==&queue&&w==&read_work&&io_online);}
static void cancel_work_sync(struct work_struct*w){assert(w==&read_work&&!io_online&&terminate_read&&!bluez_io_lock&&!bluez_state_lock);cancelled++;}
void slsi_bt_notify_failure(void);
static int vendor_open(struct inode*i,struct file*f){(void)i;(void)f;assert(!bluez_state_lock&&!bluez_io_lock);opened++;if(inject_failure)slsi_bt_notify_failure();return inject_open_error;}
static int vendor_release(struct inode*i,struct file*f){(void)i;(void)f;assert(!bluez_state_lock&&!bluez_io_lock&&!io_online);released++;return 0;}
static struct file_operations fops={vendor_open,vendor_release};
static const struct file_operations *bt_fs=&fops;
static struct {bool h4_users;} bt_service;
static int h4_open_claim,service_start_rc;
static int atomic_cmpxchg(int*p,int old,int new){int v=*p;if(v==old)*p=new;return v;}
static void atomic_set(int*p,int v){*p=v;}
static int slsi_sm_bt_service_start(void){return service_start_rc;}
'''
cases=r'''
int main(void){
  assert(bluez_read_transport()==-ESHUTDOWN && rx==0);
  assert(bluez_write_transport("a",1)==-ESHUTDOWN && tx==0);
  assert(slsi_bt_open(hdev)==-ENODEV && opened==0);
  bluez_live=true;requested=true;state_generation=1;registered_generation=0;
  assert(slsi_bt_open(hdev)==-ENODEV && opened==0);
  registered_generation=1;
  inject_open_error=-EIO;assert(slsi_bt_open(hdev)==-EIO && !wq && !io_online);inject_open_error=0;
  assert(slsi_bt_open(hdev)==0 && io_online && !terminate_read);
  assert(bluez_read_transport()==7 && rx==1);
  assert(bluez_write_transport("ab",2)==2 && tx==1);
  slsi_bt_notify_failure();assert(transport_failed&&!requested&&terminate_read&&scheduled==1);
  assert(bluez_read_transport()==-ESHUTDOWN&&bluez_write_transport("a",1)==-ESHUTDOWN&&rx==1&&tx==1);
  assert(bluez_request(true)==-ENODEV);
  slsi_bt_quiesce_io();assert(!io_online);
  assert(slsi_bt_close(hdev)==0&&released==1&&cancelled==1&&!wq);
  transport_failed=false;requested=true;state_generation++;registered_generation=state_generation;
  inject_failure=1;assert(slsi_bt_open(hdev)==-ENODEV&&!io_online&&!wq&&released==2);inject_failure=0;
  transport_failed=false;requested=true;state_generation++;registered_generation=state_generation;
  assert(slsi_bt_open(hdev)==0);assert(bluez_request(false)==0&&terminate_read);
  assert(bluez_write_transport("a",1)==-ESHUTDOWN);assert(slsi_bt_close(hdev)==0);
  service_start_rc=-EIO;assert(scsc_bt_h4_open(0,0)==-EIO&&h4_open_claim==0);
  service_start_rc=0;assert(scsc_bt_h4_open(0,0)==0&&h4_open_claim==1&&bt_service.h4_users);
  assert(scsc_bt_h4_open(0,0)==-EBUSY&&h4_open_claim==1);
  return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
    tmp=Path(d);p=tmp/'mock.c';p.write_text(mock+helpers+open_close+fail+request+claim+cases)
    subprocess.run(['gcc','-std=gnu11','-Wall','-Werror','-Wno-unused-parameter','-Wno-unused-function',str(p),'-o',str(tmp/'mock')],check=True)
    subprocess.run([str(tmp/'mock')],check=True)
    for n,v in new.items():
        p=tmp/Path(n).name;p.write_bytes(v)
        subprocess.run(['gcc','-fpreprocessed','-E','-x','c',str(p),'-o','/dev/null'],check=True,capture_output=True)
# Source-order checks use actual transformed functions and actual core callbacks.
remove=between(mod,'static void slsi_bt_service_remove(','/* BT service driver registration interface */')
assert remove.index('slsi_bt_notify_remove();')<remove.index('slsi_bt_quiesce_io();')<remove.index('wait_for_completion_timeout')<remove.index('slsi_sm_bt_service_stop()')
assert 'mutex_unlock(&bt_start_mutex);\n\tslsi_bt_quiesce_io();\n\tmutex_lock(&bt_start_mutex);' in remove
assert 'bluez_io_lock' not in fail and 'cancel_work' not in fail and 'hci_unregister_dev' not in fail
assert 'if (kernel_buffer)\n\t\t\t\treturn -EAGAIN;' in shm
assert 'if (kernel_buffer && ret < 0)\n\t\t\tbreak;' in shm
assert 'atomic_set(&h4_open_claim, 0);' in between(mod,'static int scsc_bt_h4_release(','#ifdef CONFIG_SCSC_ANT\nstatic int scsc_ant_release(')
mx=core['source/drivers/misc/samsung/scsc/mxman.c'].decode();svc=core['source/drivers/misc/samsung/scsc/scsc_service.c'].decode()
assert 'srvman_freeze_services(srvman, &mxman->last_syserr);' in mx
assert 'mutex_unlock(&mxman->mxman_mutex);\n\tif (!mxman_recovery_disabled()) {\n\t\tSCSC_TAG_INFO(MXMAN, "Calling srvman_unfreeze_services' in mx
assert 'mutex_lock(&mxman->mxman_mutex);' in between(mx,'int mxman_force_panic(','int mxman_suspend(')
assert 'mutex_lock(&srvman->service_list_mutex);' in between(svc,'void srvman_freeze_services(','void srvman_freeze_sub_system(')
# Negative inputs and one build call in the effective entry point.
rejects=0
for n in old:
    if new[n]==old[n]:continue
    damaged=dict(old);damaged[n]=b'bad'
    try:m.transform(damaged)
    except (RuntimeError,ValueError):rejects+=1
    else:raise AssertionError(n)
for name, digest in [(m.PREVIOUS,m.CORE_SHA),(m.CORE,m.PREVIOUS_SHA)]:
    try:m.exact(base/name,digest)
    except RuntimeError:rejects+=1
    else:raise AssertionError(name)
assert rejects==6
node=ast.parse((base/'e850-build-wlbt-lifecycle.py').read_text())
host=next(n for n in node.body if isinstance(n,ast.FunctionDef) and n.name=='host')
assert sum(isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr=='build' for x in ast.walk(host))==1
print('ACTUAL_26_AND_175_MEMBER_REPLAY_PASS; 4 transforms; 5 lexical checks; actual extracted C helper mock PASS; 6 rejection cases; single build AST PASS; WSL/KERNEL NOT_RUN')

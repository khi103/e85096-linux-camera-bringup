#!/usr/bin/env python3
"""Replay actual PM evidence and test reviewed source/transport logic locally.
Requires the private archive path; no kernel or board I/O."""
import importlib.util, sys, ast, hashlib, re, subprocess, tempfile, shutil, zipfile
from pathlib import Path

def load(path):
    spec=importlib.util.spec_from_file_location('candidate',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def reject(fn):
    try:fn()
    except (RuntimeError,KeyError,ValueError):return
    raise AssertionError("Invalid input was accepted")

def cfunc(s,name):
    m=re.search(r'(?m)^[^;\n]*\b'+re.escape(name)+r'\([^;]*?\)\n\{',s)
    assert m, name
    i=m.end();depth=1
    while depth:
        if s[i]=='{':depth+=1
        elif s[i]=='}':depth-=1
        i+=1
    return s[m.start():i]

def compile_run(code,folder,name):
    src=folder/(name+'.c');exe=folder/name
    src.write_text(code)
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',str(src),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)

def main():
    m=load(Path(sys.argv[1]));raw=Path(sys.argv[2]).read_bytes();d=m.actual_pm(raw)
    changes=m.source_updates(d)
    assert {n:m.sha(v) for n,v in changes.items()}==m.REVIEWED_OUTPUT_SHA
    assert len(changes)==5
    shm=changes[m.BT+'/scsc_shm.c'].decode()
    bluez=changes[m.BT+'/scsc_bluez.c'].decode()
    module=changes[m.BT+'/scsc_bt_module.c'].decode()
    assert 'linux/wakelock.h' not in bluez
    assert 'HCI_PRIMARY' in bluez and 'HCI_BREDR' not in bluez
    assert 'module_init(' not in bluez and 'module_exit(' not in bluez
    assert len(re.findall(r'(?m)^module_init\(',module))==2 and len(re.findall(r'(?m)^module_exit\(',module))==2
    assert 'set_fs(' not in shm+bluez and 'KERNEL_DS' not in shm+bluez
    assert len(re.findall(r'\bscsc_copy_out\(kernel_buffer,',shm))==7
    assert len(re.findall(r'\bscsc_copy_in\(kernel_buffer,',shm))==1
    for n in ('scsc_bt_shm_h4_read','scsc_bt_shm_h4_write','scsc_bt_shm_h4_queue_sync_helper'):
        assert n+'_buffer(' in cfunc(shm,n) and 'false' in cfunc(shm,n)
    for n in ('scsc_bt_shm_h4_kernel_read','scsc_bt_shm_h4_kernel_write'):
        assert 'true' in cfunc(shm,n)
    assert 'wake_lock_init(NULL, &bt_service.read_wake_lock.ws,' in module
    assert 'wake_lock_destroy(&bt_service.write_wake_lock);' in module
    assert 'cancel_work_sync(&lifecycle_work);' in bluez
    assert 'slsi_bluez_exit();' in module
    assert 'READ_ONCE(terminate_read)' in bluez
    assert 'rfkill_init_sw_state(btz_rfkill, true);' in bluez
    # Source is exact archive-pinned; reject corruption, unexpected anchors,
    # and missing source. These are local guards, not ARM64 compilation.
    reject(lambda:m.actual_pm(raw[:-1]))
    reject(lambda:m.actual_pm(b'bad'))
    reject(lambda:m.once_text('abc','d','e'))
    reject(lambda:m.once_text('aba','a','e'))
    reject(lambda:m.append_arg('f(', 'f','f','bool x'))
    bad=dict(d);bad.pop('source/'+m.BT+'/scsc_bluez.c')
    reject(lambda:m.source_updates(bad))
    bad=dict(d);k='source/'+m.BT+'/scsc_bluez.c';bad[k]=bad[k].replace(b'#include <linux/wakelock.h>',b'#include <linux/pm.h>')
    reject(lambda:m.source_updates(bad))
    bad=dict(d);k='source/'+m.BT+'/scsc_shm.c';bad[k]=bad[k].replace(b'copy_from_user(',b'memcpy(',1)
    reject(lambda:m.source_updates(bad))
    with tempfile.TemporaryDirectory() as t:
        folder=Path(t)
        # Compile actual generated copy helpers. Mock usercopy deliberately
        # rejects or records operations; kernel-only path never enters it.
        code=r"""
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <assert.h>
#define __user
#define __force
static int user_out, user_in, fail_copy;
static unsigned long copy_to_user(void *d,const void *s,size_t n) {
 user_out++; if(fail_copy)return n; memcpy(d,s,n); return 0;
}
static unsigned long copy_from_user(void *d,const void *s,size_t n) {
 user_in++; if(fail_copy)return n; memcpy(d,s,n); return 0;
}
"""+m.COPY_HELPERS+r"""
int main(void) {
 char dst[5]={0}; const char src[5]="abcd";
 assert(scsc_copy_out(false,dst,src,5)==0 && user_out==1 && !strcmp(dst,src));
 assert(scsc_copy_in(false,dst,src,5)==0 && user_in==1);
 fail_copy=1; memset(dst,0,5);
 assert(scsc_copy_out(false,dst,src,5)==5 && user_out==2 && dst[0]==0);
 assert(scsc_copy_in(false,dst,src,5)==5 && user_in==2);
 assert(scsc_copy_out(true,dst,src,5)==0 && user_out==2 && !strcmp(dst,src));
 memset(dst,0,5);
 assert(scsc_copy_in(true,dst,src,5)==0 && user_in==2 && !strcmp(dst,src));
 return 0;
}
"""
        compile_run(code,folder,'copy')
        # Compile actual generated send implementation with explicit skb
        # ownership mocks. The mock never allows access after a free.
        code=r"""
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
#include <errno.h>
#include <sys/types.h>
typedef uint8_t u8;
#define GFP_ATOMIC 0
#define HCI_COMMAND_PKT 1
#define HCI_ACLDATA_PKT 2
#define READ_ONCE(x) (x)
struct sk_buff {size_t len;u8 type;u8 data[8];bool freed;};
struct hci_dev {struct {size_t byte_tx,cmd_tx,acl_tx;} stat;};
static void *wq=(void *)1;
static int alloc_fail,copy_fail,write_result;
static int writes;
static u8 last[9];
static u8 hci_skb_pkt_type(struct sk_buff *s){assert(!s->freed);return s->type;}
static void *kmalloc(size_t n,int flags){(void)flags;return alloc_fail?NULL:malloc(n);}
static void kfree(void *p){free(p);}
static int skb_copy_bits(struct sk_buff *s,int off,void *dst,size_t n){
 assert(!s->freed); if(copy_fail)return -EIO;memcpy(dst,s->data+off,n);return 0;
}
static ssize_t scsc_bt_shm_h4_kernel_write(const char *buf,size_t n){
 writes++;assert(n<=sizeof(last));memcpy(last,buf,n);
 return write_result==99?(ssize_t)n:write_result;
}
static void kfree_skb(struct sk_buff *s){assert(!s->freed);s->freed=true;s->len=0;}
"""+cfunc(bluez,'slsi_bt_send_frame').replace('scsc_bt_shm_h4_kernel_write(frame,','scsc_bt_shm_h4_kernel_write((const char *)frame,')+r"""
int main(void){
 struct hci_dev d={0}; struct sk_buff s={.len=3,.type=1,.data={7,8,9}};
 write_result=99;
 assert(slsi_bt_send_frame(&d,&s)==0 && s.freed && d.stat.byte_tx==4 && d.stat.cmd_tx==1 && last[0]==1 && last[3]==9);
 s=(struct sk_buff){.len=3,.type=2,.data={1,2,3}};
 assert(slsi_bt_send_frame(&d,&s)==0 && s.freed && d.stat.acl_tx==1 && d.stat.byte_tx==8);
 s=(struct sk_buff){.len=3,.type=1};
 write_result=-EIO; assert(slsi_bt_send_frame(&d,&s)==-EIO && !s.freed && d.stat.byte_tx==8);
 write_result=2; assert(slsi_bt_send_frame(&d,&s)==-EIO && !s.freed);
 alloc_fail=1; assert(slsi_bt_send_frame(&d,&s)==-ENOMEM && !s.freed);
 alloc_fail=0;copy_fail=1;assert(slsi_bt_send_frame(&d,&s)==-EIO && !s.freed);
 copy_fail=0;s.type=3;assert(slsi_bt_send_frame(&d,&s)==-EOPNOTSUPP && !s.freed);
 s.type=1;wq=NULL;assert(slsi_bt_send_frame(&d,&s)==-EINVAL && !s.freed);
 return 0;
}
"""
        compile_run(code,folder,'send')
    tr=ast.parse(Path(sys.argv[1]).read_text());mainfn=next(x for x in tr.body if isinstance(x,ast.FunctionDef) and x.name=='main')
    builds=[x for x in ast.walk(mainfn) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr=='build']
    assert len(builds)==1 and 'modules_prepare' not in ast.unparse(builds[0]) and 'olddefconfig' not in ast.unparse(builds[0])
    print('ACTUAL_19_MEMBER_ARCHIVE_AND_FIVE_SOURCE_TRANSFORMS_PASS')
    print('USER_KERNEL_COPY_AND_TX_OWNERSHIP_C_FIXTURES_PASS')
    print('EIGHT_NEGATIVE_GUARDS_AND_SCOPED_ENTRYPOINT_PASS')
if __name__=='__main__':main()

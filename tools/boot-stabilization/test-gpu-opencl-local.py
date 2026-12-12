#!/usr/bin/env python3
"""Actual archive replay, native ELF parser and C mock OpenCL ABI only."""
import hashlib, json, os, re, struct, subprocess, tempfile, types, zipfile, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent; D=HERE/'ov_resume'
def load(p):
    m=types.ModuleType(p.stem);m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);return m
n=load(HERE/'e850-gpu-opencl-test.py');drm=load(HERE/n.PREV);prev=load(HERE/drm.PREV);f=load(HERE/'e850-functional-preflight.py');r=load(HERE/'e850-ov-runtime-controller.py')
want,needed,_=prev.actual((HERE/prev.EVID).read_bytes());_,old=drm.previous((HERE/drm.PRIOR).read_bytes(),prev,want,needed);raw=(HERE/n.EVID).read_bytes();k,report=n.actual(raw,old,drm);assert len(drm.records(k))==1885
remaining,prior=r.actual_stage((HERE/f.PRIOR).read_bytes());p=load(D/'e850-prepare-ov-acceptance.py');ov,prof,plan=p.staged((D/p.STAGE_ZIP).read_bytes(),(D/p.RELEASE).read_bytes());staged={**remaining,**ov};assert k.startswith(prior) and len(staged)==19
base=load(D/'e850-platform-acceptance.py');promote=load(D/'e850-promote-platform-default.py');cold=load(D/'e850-cold-platform.py')
with zipfile.ZipFile(D/'e850-autonomous-trial-20261212-014705-9c58b9.zip') as z:mf=json.loads(z.read('deployment-manifest.json'))
with zipfile.ZipFile(D/'e850-boot-core-20261212-184609-658blt5q.zip') as z:installed=json.loads(z.read('installed-service/startup-plan.json'))
required=tuple(v['name'] for v in installed['modules'])+('e850_tmu_init_read',);promote.LAST=cold.LAST;promote.KMSG_SHA=cold.KMSG_SHA
code=n.target(drm,prev,promote,base,installed['bootargs'],mf,required,cold.BOOT,staged,prof,k,want,needed);compile(code,'target','exec');assert b'DEP_LAST=1884' in code and b'GPU_OPENCL_PHASE_COMPLETE' in code
neg=0
def reject(fn):
    global neg
    try:fn()
    except (RuntimeError,ValueError,KeyError,FileNotFoundError,struct.error):neg+=1
    else:raise AssertionError('expected rejection')
reject(lambda:n.actual(raw[:-1],old,drm));reject(lambda:n.actual(raw,old[:-1],drm))
ns=dict(P=Path,need=n.need,re=re);exec(n.ELF,ns);meta=ns['elfmeta'];closure=ns['closure']
# Real native ELF closure with actual version requirements (host x86-64 only).
roots=[Path('/lib/x86_64-linux-gnu/libstdc++.so.6'),Path('/lib/x86_64-linux-gnu/libm.so.6')]
def lookup(x):
    p=[d/x for d in (Path('/lib/x86_64-linux-gnu'),Path('/lib64')) if (d/x).is_file()];assert p;return p[0]
graph=closure(roots,lookup,lambda p:meta(p,62));assert graph['matched_version_count']>20 and not graph['weak_missing']
for path,entry in graph['objects'].items():
    dyn=subprocess.check_output(['readelf','-dW',path],text=True);assert re.findall(r'\(NEEDED\).*?\[(.*?)\]',dyn)==entry['needed']
reject(lambda:meta(roots[0],183));reject(lambda:closure(roots,lambda x:Path('/missing-file'),lambda p:meta(p,62)))
# Mutated version provider metadata must fail.
def badmeta(p):
    v=meta(p,62)
    if v['soname']==['libc.so.6']:v['version_defs']=[]
    return v
reject(lambda:closure(roots,lookup,badmeta))
# Compile a synthetic implementation of the exact OpenCL C signatures. This is
# NOT a GPU implementation and performs calculation on the host CPU solely for testing.
C=r'''
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
typedef void *V; typedef uint32_t U; typedef int32_t I; typedef uint64_t L;
static U a[256],b[256],out[256];static int dispatched=0,rels=0;static int bad=0;static int cpu=0;
void config(int x,int y){bad=x;cpu=y;dispatched=0;rels=0;}
int calls(void){return dispatched;} int releases(void){return rels;}
I clGetPlatformIDs(U n,V *v,U *c){if(c)*c=1;if(v&&n==1)*v=(V)1;return 0;}
I clGetDeviceIDs(V p,L t,U n,V*v,U*c){if(p!=(V)1||t!=4)return -99;if(c)*c=1;if(v&&n==1)*v=(V)2;return 0;}
I clGetDeviceInfo(V d,U k,size_t s,V o,size_t*n){if(d!=(V)2)return -98;if(k==0x1000){L type=cpu?2:4;if(s!=8||!o)return -97;memcpy(o,&type,8);return 0;}const char *t=k==0x102b?"Mali-G52":k==0x102c?"ARM":k==0x102d?"mock":k==0x102f?"OpenCL mock":0;if(!t)return -96;size_t z=strlen(t)+1;if(n)*n=z;if(o){if(s<z)return -95;memcpy(o,t,z);}return 0;}
V clCreateContext(const intptr_t *p,U n,V*d,V cb,V u,I*e){if(!p||p[0]!=0x1084||p[1]!=1||p[2]||n!=1||*d!=(V)2){*e=-94;return 0;}*e=0;return(V)3;}
V clCreateCommandQueue(V c,V d,L props,I*e){*e=(c!=(V)3||d!=(V)2||props)?-93:0;return(V)4;}
V clCreateProgramWithSource(V c,U n,const char**s,const size_t*l,I*e){*e=(c!=(V)3||n!=1||!s||!l||!*l)?-92:0;return(V)5;}
I clBuildProgram(V p,U n,V*d,const char*o,V cb,V u){return p==(V)5&&n==1&&*d==(V)2?0:-91;}
V clCreateKernel(V p,const char*n,I*e){*e=(p!=(V)5||strcmp(n,"check"))?-90:0;return(V)6;}
static int j=0;V clCreateBuffer(V c,L f,size_t n,V h,I*e){if(c!=(V)3||n!=1024||!h){*e=-89;return 0;}int x=(j++%3);if(f!=(x==2?34:36)){*e=-88;return 0;}memcpy(x==0?a:x==1?b:out,h,n);*e=0;return(V)(intptr_t)(7+x);}
I clSetKernelArg(V k,U i,size_t s,V p){return k==(V)6&&i<3&&s==8&&*(V*)p==(V)(intptr_t)(7+i)?0:-87;}
I clEnqueueNDRangeKernel(V q,V k,U d,const size_t*o,const size_t*g,const size_t*l,U n,V*w,V*e){if(q!=(V)4||k!=(V)6||d!=1||o||!g||*g!=256||l||n||w||!e)return -86;for(U i=0;i<256;i++)out[i]=(a[i]*1664525u+b[i])^(i*2246822519u);if(bad)out[7]^=1;*e=(V)10;dispatched++;return 0;}
I clEnqueueReadBuffer(V q,V m,U blocking,size_t off,size_t n,V p,U c,V*w,V*e){if(q!=(V)4||m!=(V)9||blocking!=1||off||n!=1024||!p||c||w||e)return -85;memcpy(p,out,n);return 0;}
I clFinish(V q){return q==(V)4?0:-84;}
I clGetEventInfo(V e,U k,size_t s,V p,size_t*r){if(e!=(V)10||k!=0x11d3||s!=4||!p)return -83;*(I*)p=0;return 0;}
#define RELEASE(n) I clRelease##n(V p){if(!p)return -82;rels++;return 0;}
RELEASE(Event) RELEASE(MemObject) RELEASE(Kernel) RELEASE(Program) RELEASE(CommandQueue) RELEASE(Context)
'''
import ctypes
w={};exec(compile(n.WORKER,'worker','exec'),w);calls=[]
with tempfile.TemporaryDirectory() as t:
    p=Path(t);(p/'mock.c').write_text(C);subprocess.run(['cc','-Wall','-Wextra','-Wno-unused-parameter','-shared','-fPIC',str(p/'mock.c'),'-o',str(p/'mock.so')],check=True);lib=ctypes.CDLL(str(p/'mock.so'))
    lib.config(0,0);maps=['/opt/e850-gpu-r38p0/libmali.so.0.38.0','/opt/e850-gpu-r38p0/libOpenCL.so.2.1.0','/opt/e850-gpu-r38p0-deps/libdrm.so.2.4.0'];job=w['run'](lib,lambda:maps,lambda:calls.append('approved'));job['peak_temp_mC']={'LITTLE0':34000,'LITTLE1':33000,'G3D':32000};n.verify_job(job);assert calls==['approved'] and lib.calls()==1 and lib.releases()==8
    reject(lambda:n.verify_job(dict(job,output=[0]*256)));reject(lambda:n.verify_job(dict(job,device_type=2)));reject(lambda:n.verify_job(dict(job,peak_temp_mC={'LITTLE0':55000,'LITTLE1':33000,'G3D':32000})))
    lib.config(1,0);reject(lambda:w['run'](lib,lambda:maps,lambda:None));assert lib.calls()==1
    lib.config(0,1);reject(lambda:w['run'](lib,lambda:maps,lambda:None));assert lib.calls()==0
    lib.config(0,0);reject(lambda:w['run'](lib,lambda:maps,lambda:n.need(False,'approval denied')));assert lib.calls()==0
print('ACTUAL_DRM_AND_19_STAGED_MANIFEST_REPLAY_PASS; seq0..1884')
print('NATIVE_X86_ELF_VERSION_GRAPH_PASS',graph['matched_version_count'],'matched versions; not ARM runtime')
print('SYNTHETIC_OPENCL_C_ABI_VECTOR_AND_8_RELEASES_PASS; one dispatch, CPU mock only; rejects',neg)

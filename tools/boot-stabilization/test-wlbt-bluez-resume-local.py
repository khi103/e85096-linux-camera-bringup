from pathlib import Path
import importlib.util, subprocess, tempfile, os, json, ast
P=Path(__file__).resolve().parent;p=P/'e850-resume-wlbt-bluez.py'
def load(p):
 s=importlib.util.spec_from_file_location(p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load(p);old=load(P/'e850-prepare-wlbt-bluez.py');raw=(P/m.FAIL).read_bytes();work=Path(next(s[5:] for s in raw.decode().splitlines() if s.startswith('WORK ')));tail=m.prior_stop(raw,work)
assert 'configuration written to .config' in tail
cfg,sym,g=m.evidence((P/'residual-inputs'/m.EVID).read_bytes());rows,ex,filtered=m.split_exports(sym);m.prior((P/m.LOG).read_bytes());expected=cfg.replace(b'# CONFIG_SCSC_BT_BLUEZ is not set',b'CONFIG_SCSC_BT_BLUEZ=m')
rejects=0
def reject(fn):
 global rejects
 try:fn()
 except RuntimeError:rejects+=1;return
 raise AssertionError('expected rejection')
reject(lambda:old.config_delta(cfg,expected));m.config_delta(cfg,expected)
reject(lambda:m.config_delta(cfg,expected.replace(b'CONFIG_SCSC_BT_BLUEZ=m',b'CONFIG_SCSC_BT_BLUEZ=y')))
reject(lambda:m.config_delta(cfg,cfg));reject(lambda:m.config_delta(cfg,expected.replace(b'CONFIG_BT=y',b'CONFIG_BT=m')))
reject(lambda:m.config_delta(cfg,expected+b'\nCONFIG_BT=y\n'));reject(lambda:m.prior_stop(raw+b'x',m.OUT/m.WORK));reject(lambda:m.prior_stop(raw,m.OUT/'different'))
K=m.KEY
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 # Actual installed host Kconfig tool (not vendor 5.10): demonstrate upper bound.
 k=d/'Kconfig';k.write_text('mainmenu "fixture"\nconfig MODULES\n bool "Enable modules"\n modules\n default y\nconfig SCSC_BT\n tristate "BT"\n default m\nconfig SCSC_BT_BLUEZ\n tristate "BlueZ"\n depends on SCSC_BT\n');c=d/'.config';c.write_text('CONFIG_MODULES=y\nCONFIG_SCSC_BT=m\nCONFIG_SCSC_BT_BLUEZ=y\n')
 conf=Path('/usr/lib/linux-kbuild-6.12.107+deb13/scripts/kconfig/conf');subprocess.run([str(conf),'--olddefconfig',str(k)],cwd=d,env=dict(os.environ,KCONFIG_CONFIG=str(c)),check=True,capture_output=True);assert m.config(c.read_bytes())[K]=='m';m.option_type(k.read_bytes());reject(lambda:m.option_type(k.read_text().replace('tristate "BlueZ"','bool "BlueZ"').encode()))
 # Actual C preprocessor tests for the exact module-aware transforms.
 forms=[('#ifdef '+K,True),('#ifndef '+K,False),('#if defined('+K+')',True),('#if !defined '+K,False),('#if defined('+K+') && 1',True),('#if defined('+K+') || defined('+K+'_MODULE)',True)]
 def cpp(data,state):
  flags=[] if state=='n' else ['-D'+K+('_MODULE' if state=='m' else '')+'=1'];return subprocess.check_output(['cc','-E','-P','-x','c',*flags,'-'],input=data).decode().strip()
 for line,positive in forms:
  data=(line+'\nON\n#else\nOFF\n#endif\n').encode();new,n=m.c_module_aware(data)
  for state in ('y','m','n'):assert cpp(new,state)==('ON' if ((state!='n')==positive) else 'OFF'),(line,state,new,cpp(new,state))
  assert cpp(new,'y')==cpp(data,'y') and cpp(new,'n')==cpp(data,'n')
 assert m.c_module_aware(b'#if IS_ENABLED(CONFIG_SCSC_BT_BLUEZ)\n#endif\n')[1]==0
 reject(lambda:m.c_module_aware(('#if '+K+'\n#endif\n').encode()))
 # GNU Make evaluation of conditional feature inclusion. Preserve y/n behavior.
 for cmp in ('ifeq','ifneq'):
  data=(cmp+' ($('+K+'),y)\nVAL := ON\nelse\nVAL := OFF\nendif\nall:\n\t@echo $(VAL)\n').encode();new,n=m.make_module_aware(data);assert n==1
  (d/'Makefile').write_bytes(new)
  for state in ('y','m',''):
   result=subprocess.check_output(['make','-s','-f',str(d/'Makefile'),K+'='+state],cwd=d).decode().strip();assert result==('ON' if ((state!='')==(cmp=='ifeq')) else 'OFF'),(cmp,state,new,result)
 reject(lambda:m.make_module_aware(('ifeq (y,$('+K+'))\nendif\n').encode()))
 # Actual ABI table fixtures: original 4 exports and all 3 HCI functions.
 exbytes=b''.join(l for l in sym.splitlines(keepends=True) if m.own(l.split()[2].decode()));m.check_exports(exbytes,ex)
 imp=b''.join(('0x%08x %s\n'%(rows[n][0],n)).encode() for n in sorted(m.HCI|{'module_layout'}));assert len(m.imports(imp,rows,True)[0])==4
 reject(lambda:m.imports(imp.replace(b'hci_recv_frame',b'nonexistent'),rows,True));reject(lambda:m.imports(b''.join(l for l in imp.splitlines(keepends=True) if b'hci_register_dev' not in l),rows,True))
 # Real git fixture: verify staged baseline delta + exact only allowed edits.
 helper=m.helper(P/m.HELPER);tree=d/'repo';tree.mkdir();helper.git(tree,'init','-q');helper.git(tree,'config','user.name','Fixture');helper.git(tree,'config','user.email','fixture@example.invalid');b=tree/m.BT;b.mkdir(parents=True);(b/'scsc_bt_module.c').write_text('#ifdef '+K+'\nint f;\n#endif\n');(tree/'baseline').write_text('a\n');helper.git(tree,'add','.');helper.git(tree,'commit','-qm','fixture');helper.HEAD=helper.git(tree,'rev-parse','HEAD').decode().strip();(tree/'baseline').write_text('b\n');helper.git(tree,'add','baseline');delta=helper.git(tree,'diff','--cached','--no-ext-diff','--no-textconv','--binary','HEAD');m.source_clean(helper,tree,delta,{});n=m.BT+'/scsc_bt_module.c';new,_=m.c_module_aware((tree/n).read_bytes());(tree/n).write_bytes(new);m.source_clean(helper,tree,delta,{n:new});reject(lambda:m.source_clean(helper,tree,delta,{}));(tree/'other').write_text('bad');reject(lambda:m.source_clean(helper,tree,delta,{n:new}))
 # Ensure actual entrypoint uses the retained work and only prepare/modules.
 source=p.read_text();module=ast.parse(source);main=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='main');calls=[n for n in ast.walk(main) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='build'];assert len(calls)==2 and 'olddefconfig' not in ast.unparse(main) and 'resume_workspace(b, work, delta, cfg, paths, note)' in ast.unparse(main);assert 'scsc_bluez.o' in ast.unparse(main)
 print('LOCAL_PASS: actual STOP log/STEP48 ABI and config; old gate rejection and m acceptance; host Kconfig fixture; 18 CPP and 6 Make cases; real git source guard; %d negatives; actual WSL NOT RUN'%rejects)

"""CPU-only regression for MusicAI Studio. No model code or GPU launched.
Usage: python test_musicai_cpu.py MusicAI_v16_beta1.py MusicAI_v16_alpha7.py
Optional browser test is in test_musicai_wave_browser.py.
"""
import ast, copy, tempfile, pathlib, sys, subprocess, json, types, hashlib, py_compile, unittest
from unittest.mock import patch
import numpy as np
import soundfile as sf
P=pathlib.Path
TARGET=P(sys.argv[1]) if len(sys.argv)>1 else P(__file__).with_name('MusicAI_v16_beta1.py')
BASE=P(sys.argv[2]) if len(sys.argv)>2 else P(__file__).with_name('MusicAI_v16_alpha7.py')
T=ast.parse(TARGET.read_text()); OLD=ast.parse(BASE.read_text()); py_compile.compile(str(TARGET),doraise=True)
CELLS=[n for n in T.body if isinstance(n,ast.FunctionDef) and n.decorator_list]; OWN={}; DEFS=[]
for i,c in enumerate(CELLS):
 r=c.body[-1]; assert isinstance(r,ast.Return)
 names=[] if r.value is None else [x.id for x in r.value.elts] if isinstance(r.value,ast.Tuple) else [r.value.id]
 for n in names: assert n not in OWN,n;OWN[n]=i
 DEFS.append(names)
ORDER=[];visiting=set()
def walk(i):
 if i in ORDER:return
 assert i not in visiting;visiting.add(i)
 for a in CELLS[i].args.args:walk(OWN[a.arg])
 visiting.remove(i);ORDER.append(i)
for i in range(len(CELLS)):walk(i)
def embedded(t,name):return next(ast.literal_eval(x.value) for x in ast.walk(t) if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id==name for y in x.targets))
def node(t,name):return next(x for x in ast.walk(t) if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name==name)
NS={}; mc=CELLS[2]; nodes=[n for n in mc.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.ClassDef)) or (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ('registry','AUDIO_SOURCE','WORKER_SOURCE') for t in n.targets))];exec(compile(ast.Module(body=nodes,type_ignores=[]),str(TARGET),'exec'),NS)
M=NS['Manager']; REG=NS['registry']; MODEL='acestep-v15-xl-turbo'; SFT='acestep-v15-xl-sft'
AUDIO={'__name__':'cpu_test'};exec(NS['AUDIO_SOURCE'],AUDIO)
def function(i):
 c=copy.deepcopy(CELLS[i]);c.decorator_list=[];c.name='run_cell';env={};exec(compile(ast.Module(body=[c],type_ignores=[]),'cell','exec'),env);return env['run_cell']
def cell(name):return function(OWN[name])
class W:
 def __init__(self,*args,**kw):
  self.args=args;self.kw=kw;self.value=kw.get('value');self.text=str(args[0]) if args else '';self.cb=kw.get('on_click') or kw.get('on_change');self.disabled=kw.get('disabled',False)
  options=kw.get('options',args[0] if args and isinstance(args[0],dict) else None)
  if isinstance(options,dict) and isinstance(self.value,str) and self.value in options:self.value=options[self.value]
  if self.value is None and kw.get('filetypes'):self.value=[]
 def style(self,*a,**k):return self
 def callout(self,*a,**k):return self
 def batch(self,**kw):return W(value={k:v.value for k,v in kw.items()})
 def click(self):
  assert not self.disabled
  self.value=self.cb(self.value)
class Mo:
 ui=types.SimpleNamespace(**{k:W for k in ['radio','button','text','text_area','dropdown','tabs','slider','checkbox','file','range_slider','refresh','table','anywidget']})
 md=plain_text=vstack=hstack=accordion=audio=Html=download=W
 def state(self,v,**kw):
  a=[v];return lambda:a[0],lambda x:a.__setitem__(0,x)
MO=Mo()
class FS:
 def __init__(self,root):self.root=P(root);self.reads=0;self.writes=0;self.lists=0;self.fail=None
 def exists(self,p):return (self.root/p).exists()
 def makedirs(self,p,exist_ok=False):(self.root/p).mkdir(parents=True,exist_ok=exist_ok)
 def invalidate_cache(self,p):pass
 def ls(self,p,detail=False):self.lists+=1;return [str(x.relative_to(self.root)) for x in (self.root/p).iterdir()]
 def open(self,p,m):
  if self.fail and self.fail(p):raise OSError('injected failure')
  if 'w' in m:self.writes+=1
  else:self.reads+=1
  return (self.root/p).open(m)
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=P(self.tmp.name);self.fs=FS(self.root/'drive');self.fs.makedirs('MusicAI/outputs',True);self.m=M();self.m.root=self.root/'local';self.m.root.mkdir();self.m.repo=self.m.root/'ACE-Step-1.5';self.m.result_archive={};self.m.active_model=MODEL;self.m.model=MODEL
  self.m.audio_op=lambda cmd,**kw:AUDIO[cmd](**kw)
  self.src=self.m.root/'original.wav';t=np.arange(48000*12,dtype=np.float32)/48000;x=.15*np.sin(2*np.pi*220*t);sf.write(self.src,np.column_stack([x,x]),48000,subtype='PCM_24');self.orig=self.src.read_bytes()
  self.info=dict(AUDIO['load'](str(self.src),str(self.m.root/'loaded')),name='원본',origin='원본')
 def settings(self):
  return dict(prompt='재즈 배경음악',lyrics='[Instrumental]',lm_negative_prompt='NO USER INPUT',instrumental=True,save=False,thinking=True,use_cot_caption=True,use_cot_metas=True,use_cot_language=True,use_constrained_decoding=True,duration=60,inference_steps=8,cfg=7,lm_cfg_scale=2,lm_temperature=.85,lm_top_p=.9,lm_top_k=0,repeats=2,count=2,format='wav',bpm=110,seed=42)
 def record(self):
  return dict(ok=True,error='',tracks=[dict(path=str(self.src),storage='로컬 임시 저장',metadata=self.settings())],generation_seconds=1,save_seconds=0,wall_seconds=1,saved=0,failed=0,debug='')
 def test_01_structure_and_engine(self):
  self.assertEqual(len(CELLS),79)
  for k in ('AUDIO_SOURCE','WORKER_SOURCE'):
   self.assertEqual(embedded(T,k),embedded(OLD,k));compile(embedded(T,k),k,'exec')
  for k in ('collect_edit','collect_settings','normalize_number','prepare','adopt_worker','release','switch','job','save_named_result','save_catalog_entry'):
   self.assertEqual(ast.dump(node(T,k)),ast.dump(node(OLD,k)),k)
 def test_02_all_cells_idle_and_ready(self):
  # Execute every actual Python cell in explicit topological order with mock UI, no engine initialization.
  for ready in (False,True):
   ctx={'mo':MO,'fs':self.fs,'manager':self.m,'registry':REG};self.m.active_model=MODEL if ready else None
   self.m.ready_for=lambda model:bool(ready and model==MODEL);self.m.proc=types.SimpleNamespace(pid=1)
   for i in ORDER:
    if i in (0,1,2):continue
    f=function(i);params={a.arg:ctx[a.arg] for a in CELLS[i].args.args};result=f(**params)
    defs=DEFS[i]
    if defs:
     self.assertIsInstance(result,tuple,('return tuple',i));self.assertEqual(len(result),len(defs),i);ctx.update(zip(defs,result))
   self.assertEqual(ctx['active_model'],MODEL if ready else None)
  self.m.proc=None
 def test_03_audio_preview_and_five_cpu_operations(self):
  self.assertEqual(sf.info(self.info['preview']).duration,12);self.assertEqual(sf.info(self.info['preview']).samplerate,24000);self.assertEqual(sf.info(self.info['preview']).channels,1)
  clip=AUDIO['segment_preview'](self.info['path'],1.25,4.75,str(self.m.root/'clip'));self.assertEqual(sf.info(clip['preview']).duration,3.5)
  with self.assertRaises(ValueError):AUDIO['segment_preview'](self.info['path'],1,99,str(self.m.root/'bad'))
  collect=cell('collect_edit')()[0];values,length=cell('edit_values')();sources=(self.info,self.info,'')
  for op in ('trim','loop','fade','normalize','crossfade'):
   s=collect(MODEL,sources,[2,6],values(op,{'seconds':'.5'}));out=AUDIO['prepare'](s,str(self.m.root/op));self.assertAlmostEqual(sf.info(out['tracks'][0]['path']).duration,length(s,sources),places=4)
  self.assertEqual(self.src.read_bytes(),self.orig)
 def test_04_ai_edit_preprocessing_and_preserve(self):
  collect=cell('collect_edit')()[0];values,length=cell('edit_values')();sources=(self.info,self.info,'')
  for op in ('repaint','extend_start','extend_end','bridge','cover'):
   s=collect(MODEL,sources,[3,7],values(op,{'prompt':'test','seconds':'4'}));out=AUDIO['prepare'](s,str(self.m.root/op));self.assertAlmostEqual(out['duration'],length(s,sources));self.assertIn(out['task_type'],('repaint','cover'))
   if out['task_type']=='repaint':
    a,sr=sf.read(out['src_audio'],always_2d=True);g=self.m.root/(op+'-fake.wav');sf.write(g,np.zeros_like(a),sr,subtype='PCM_24');d=self.m.root/(op+'-preserve');d.mkdir();fixed=AUDIO['preserve'](dict(s,**out),str(g),str(d));b,_=sf.read(fixed['path'],always_2d=True);i,j=round(out['repainting_start']*sr),round(out['repainting_end']*sr);self.assertTrue(np.allclose(a[:i],b[:i],atol=2e-7));self.assertTrue(np.allclose(a[j:],b[j:],atol=2e-7))
  self.assertEqual(self.src.read_bytes(),self.orig)
 def test_05_presets_and_validation(self):
  v=self.settings();self.m.save_preset(self.fs,'예능 BGM',MODEL,v);e=self.m.load_presets(self.fs)['예능 BGM'];self.assertEqual(e['settings'],v)
  for bad in [dict(v,duration=0),dict(v,seed=-1),dict(v,lm_temperature=float('nan')),dict(v,inference_steps=21),dict(v,format='exe'),dict(v,bpm=None,use_cot_metas=False),dict(v,instrumental=False,lyrics='')]:
   with self.assertRaises(ValueError):self.m.validate_preset(dict(model=MODEL,settings=bad))
  with self.assertRaises(ValueError):self.m.save_preset(self.fs,'예능 BGM',MODEL,v)
  path=self.fs.root/'MusicAI/config/generation_presets_v1.json';path.write_text('broken')
  with self.assertRaises(ValueError):self.m.save_preset(self.fs,'다른 이름',MODEL,v)
  self.assertEqual(path.read_text(),'broken')
 def test_06_preset_ui_roundtrip(self):
  v=dict(self.settings(),duration=120,count=4,format='flac',bpm=None,seed=None,lm_temperature=1.25,instrumental=False,lyrics='가사 테스트');entry=self.m.validate_preset(dict(model=MODEL,settings=v));get,set_=cell('get_preset')(MO);pick,apply=cell('preset_pick')(MO,self.m,MODEL,{'테스트':entry},set_);apply.click();self.assertEqual(get(),entry)
  numeric=cell('numeric_specs')(MO,MODEL,REG,self.m,get);inputs,text=cell('inputs')(MO,MODEL,self.m,get);adv,_=cell('advanced_inputs')(MO,MODEL,lambda x:W(),get);getters=numeric[1::2];collect=cell('collect_settings')()[0];col=collect(MODEL,inputs,text,*getters,adv);self.assertEqual({k:col[k] for k in v},v)
  self.assertEqual(cell('preset_pick')(MO,self.m,SFT,{'테스트':entry},set_),(None,None))
 def test_07_named_save_archive_restore_and_recovery(self):
  r=self.record();self.m.remember_result(r);a=self.m.save_named_result(self.fs,0,'한글 BGM',record=r);self.assertEqual((self.fs.root/a['path']).read_bytes(),self.orig);self.assertTrue(self.m.save_named_result(self.fs,0,'한글 BGM',record=r)['repeated']);self.assertEqual(self.m.save_named_result(self.fs,0,'한글 BGM 2',record=r)['path'],'MusicAI/outputs/한글 BGM 2.wav');r2=self.record();self.m.remember_result(r2);self.assertEqual(len(self.m.result_archive),2);self.m.result_archive={};self.m.restore_results();self.assertEqual(len(self.m.result_archive),2)
  self.src.unlink();restored=self.m.local_result_path(self.fs,r['tracks'][0]);self.assertEqual(restored.read_bytes(),self.orig);self.assertTrue(restored.is_relative_to(self.m.root))
  with self.assertRaises(FileNotFoundError):self.m.local_result_path(self.fs,dict(path=str(self.src),storage='../../outside.wav'))
 def test_08_library_filter_and_theme_migration(self):
  entries=[f'MusicAI/outputs/{i}.wav' for i in range(301)];p=entries[0];(self.fs.root/p).write_bytes(self.orig);self.m.save_catalog_entry(self.fs,p,dict(favorite=True,tags='예능, 예능, jazz',note='긴장감'));cat=self.m.load_catalog(self.fs);f=cell('filter_library')()[0];v=dict(format='전체',sort='즐겨찾기 우선',favorite=False);self.assertEqual(len(f(entries,cat,'',v)),301);self.assertEqual(f(entries,cat,'JAZZ',v),[p]);self.assertEqual(f(entries,cat,'',dict(v,favorite=True)),[p]);old={k:v for k,v in self.m.preferences.items() if k!='theme'};self.m.write_config(self.fs,'studio_preferences_v1.json',old);self.m.load_preferences(self.fs);self.assertEqual(self.m.preferences['theme'],'시스템');self.m.save_preferences(self.fs,dict(self.m.preferences,theme='어두운 카드'));self.m.load_preferences(self.fs);self.assertEqual(self.m.preferences['theme'],'어두운 카드')
 def test_09_gpu_worker_handoff_no_gpu(self):
  m=self.m;m.repo.mkdir();m.worker_path=m.repo/'musicai_studio_worker.py';m.worker_path.write_text(NS['WORKER_SOURCE']);m.worker_ready=True;m.log=m.root/'worker.log';m.log.touch();p=subprocess.Popen([sys.executable,'-u','-c','import sys; [print(x.strip(),flush=True) for x in sys.stdin]'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,start_new_session=True);self.addCleanup(lambda: p.kill() if p.poll() is None else None);m.proc=p;n=M();n.root=m.root;n.repo=m.repo
  try:
   self.assertTrue(n.adopt_worker(m));m.release();self.assertIsNone(p.poll());p.stdin.write('alive\n');p.stdin.flush();self.assertEqual(p.stdout.readline().strip(),'alive');n.switch();self.assertIsNone(p.poll());with_patch=patch.object(n,'command',side_effect=AssertionError('unexpected download'));with_patch.start()
   try:n.prepare(MODEL)
   finally:with_patch.stop()
   self.assertEqual(n.proc.pid,p.pid)
  finally:n.release();p.wait();p.stdout.close()
 def test_10_shared_player_and_wave_commit(self):
  get,set_=cell('get_shared_player')(MO);pick,load,clear=cell('shared_pick')(MO,MODEL,self.m,lambda:(self.info,None,''),None,None,None,set_,self.fs,False);load.click();self.assertEqual(get()[0],self.info['preview']);clear.click();self.assertIsNone(get())
  get_t,set_t=cell('get_timeline')(MO);w=W(value={'commit':1,'selection':[1.234,5.678]});i=next(i for i,c in enumerate(CELLS) if [a.arg for a in c.args.args]==['direct_waveform','manager','get_sources','set_timeline','timeline_selection']);sel=cell('timeline_selection')()[0];function(i)(w,self.m,lambda:(self.info,None,''),set_t,sel);self.assertEqual(get_t()[1],(1.23,5.68));w.value['selection']=[0,3];function(i)(w,self.m,lambda:(self.info,None,''),set_t,sel);self.assertEqual(get_t()[1],(1.23,5.68))
 def test_11_busy_guard_and_real_cpu_job(self):
  self.m.setup_thread=types.SimpleNamespace(is_alive=lambda:True)
  with self.assertRaises(RuntimeError):self.m.begin_generation(self.fs,{'cpu_edit':True})
  self.m.setup_thread=None;collect=cell('collect_edit')()[0];values=cell('edit_values')()[0];s=collect(MODEL,(self.info,None,''),[1,3],values('trim',{'save':True}));self.assertTrue(self.m.begin_generation(self.fs,s));self.m.gen_thread.join(10);self.assertFalse(self.m.gen_thread.is_alive());self.assertTrue(self.m.gen_result['ok'],self.m.gen_result);self.assertEqual(self.m.gen_result['saved'],1);self.assertEqual(sf.info(self.m.gen_result['tracks'][0]['path']).duration,2);self.assertEqual(len(self.m.result_archive),1)
 def test_12_library_scan_cache(self):
  f=cell('library_entries');scan=W(value=1);get=lambda:('idle',None);first=f(self.fs,self.m,scan,get,'');n=self.fs.lists;self.assertEqual(f(self.fs,self.m,scan,get,''),first);self.assertEqual(self.fs.lists,n);scan.value=2;f(self.fs,self.m,scan,get,'');self.assertEqual(self.fs.lists,n+1)
 def test_13_real_worker_ipc_mock_model(self):
  # Exercise the actual embedded worker and Manager.job over stdin + JSON files.
  # Fake ACE-Step classes generate deterministic synthetic WAVs, never import torch/CUDA.
  self.m.repo.mkdir();stub=self.m.repo/'acestep';stub.mkdir();(stub/'__init__.py').touch()
  (stub/'handler.py').write_text("class AceStepHandler:\n def initialize_service(self, **kwargs): return 'mock', True\n")
  (stub/'llm_inference.py').write_text("class LLMHandler:\n def initialize(self, **kwargs): return 'mock', True\n")
  (stub/'inference.py').write_text("""from types import SimpleNamespace
from pathlib import Path
import wave
class GenerationParams:
 def __init__(self,task_type,caption,lyrics,instrumental,duration,bpm,thinking,inference_steps,guidance_scale,lm_cfg_scale=2,lm_temperature=.85,lm_top_p=.9,lm_top_k=0,lm_negative_prompt='',use_cot_caption=True,use_cot_metas=True,use_cot_language=True,use_constrained_decoding=True): self.caption=caption
class GenerationConfig:
 def __init__(self,batch_size,audio_format,use_random_seed,seeds=None): self.batch_size=batch_size;self.seeds=seeds or list(range(batch_size))
def generate_music(*args,params,config,save_dir,progress):
 if params.caption=='fail':return SimpleNamespace(success=False,status_message='injected mock failure')
 result=[]
 for i,seed in enumerate(config.seeds):
  p=Path(save_dir)/f'track_{i}.wav'
  with wave.open(str(p),'wb') as w:w.setparams((1,2,8000,0,'NONE',''));w.writeframes(b'\\0\\0'*800)
  result.append(dict(path=str(p),params={'seed':seed},sample_rate=8000));progress((i+1,config.batch_size),'mock generation')
 return SimpleNamespace(success=True,audios=result)
""")
  self.m.worker_path=self.m.repo/'musicai_studio_worker.py';self.m.worker_path.write_text(NS['WORKER_SOURCE']);self.m.log=self.m.root/'worker.log'
  with self.m.log.open('w') as log:self.m.proc=subprocess.Popen([sys.executable,'-u',str(self.m.worker_path),str(__import__('os').getpid())],cwd=self.m.repo,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,text=True,start_new_session=True)
  self.addCleanup(self.m.release)
  self.assertTrue(self.m.job({'task':'load'},loading=True)['ok']);self.m.worker_ready=True
  pid=self.m.proc.pid;s=dict(self.settings(),save=True);s['guidance_scale']=1.0
  self.assertTrue(self.m.begin_generation(self.fs,s));self.m.gen_thread.join(10);self.assertFalse(self.m.gen_thread.is_alive());r=self.m.gen_result
  self.assertTrue(r['ok'],r.get('error'));self.assertEqual([t['seed'] for t in r['tracks']],[42,43,44,45]);self.assertEqual(r['saved'],4);self.assertEqual(self.m.proc.pid,pid)
  for t in r['tracks']:self.assertTrue(self.fs.exists(t['storage']));self.assertEqual(sf.info(t['path']).frames,800)
  self.assertTrue(self.m.begin_generation(self.fs,dict(s,prompt='fail',save=False,repeats=1)));self.m.gen_thread.join(10);self.assertFalse(self.m.gen_result['ok']);self.assertIsNone(self.m.proc);self.assertEqual(len(self.m.result_archive),1)
 def test_14_audio_subprocess(self):
  # Actual audio CLI process, with local Python as the test venv executable.
  self.m.repo.mkdir();p=self.m.repo/'.venv/bin/python';p.parent.mkdir(parents=True);p.write_text('#!/bin/sh\nexec '+__import__('shlex').quote(sys.executable)+' "$@"\n');p.chmod(0o700)
  result=M.audio_op(self.m,'load',src=str(self.src),out=str(self.m.root/'subprocess_audio'));self.assertEqual(sf.info(result['preview']).duration,12);self.assertEqual(self.src.read_bytes(),self.orig)
if __name__=='__main__':
 print(f'CPU-only: {len(CELLS)} cells, {len(OWN)} explicit definitions. No real ACE-Step imports, GPU or network.',flush=True)
 unittest.main(argv=[sys.argv[0]],verbosity=2)

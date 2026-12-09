"""Browser + actual Python UI adapter + CPU audio integration. No actual GPU, Drive or marimo.
Usage: python test_musicai_studio_browser.py MusicAI_v16_beta2.py MusicAI_v16_beta1.py
Place test_musicai_cpu_beta2.py next to this file.
"""
import ast,sys,shutil,types,time,base64,json,copy
from pathlib import Path
from playwright.sync_api import sync_playwright
import test_musicai_cpu_beta2 as rt

# Use existing synthetic WAV/FS/Manager fixture. Execute the actual bridge cell from deployment source.
fixture=rt.Tests();fixture.setUp();m=fixture.m;fs=fixture.fs;m.ready_for=lambda model: model==rt.MODEL;m.proc=types.SimpleNamespace(pid=1234,poll=lambda:None)
collect=rt.cell('collect_edit')()[0];values,length=rt.cell('edit_values')();bridge=rt.cell('studio_bridge')(m,fs,rt.REG,collect,values,length)[0]
source='MusicAI/outputs/테스트 <b>음원.wav';(fs.root/source).write_bytes(fixture.orig)
r=fixture.record();m.remember_result(r)
# The actual manager handles CPU edits. AI calls are recorded but not run.
actual_begin=m.begin_generation;ai_requests=[]
def begin(fs_arg,s):
    if s.get('cpu_edit'): return actual_begin(fs_arg,s)
    ai_requests.append(s)
    import threading
    def work():
        m.gen_status=('테스트 생성 중',35,'측정 중');time.sleep(3)
        rec=fixture.record();rec['tracks'][0]['path']=str(fixture.src);m.gen_result=rec;m.remember_result(rec);m.gen_status=('완료',100,'완료')
    m.gen_started=time.monotonic();m.gen_thread=threading.Thread(target=work,daemon=True);m.gen_thread.start();return True
m.begin_generation=begin
# Translator inference is mocked; verify actual UI routing and exact original/lyrics preservation.
translated_calls=[]
def translate(text):
    translated_calls.append(text);time.sleep(.4);return 'Playful jazz instrumental background music.'
bridge.translate_korean=translate
# Simulate marimo virtual-file URL route with real WAV bytes; test blocked route separately.
served={};direct_calls=[]
def direct(path):
    direct_calls.append(str(path));key=str(len(direct_calls))+'-preview'+path.suffix
    served[key]=path.read_bytes();return './@file/'+key
bridge.direct_media=direct
js=next(ast.literal_eval(x.value) for x in ast.walk(rt.T) if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_esm' for t in x.targets) and isinstance(x.value,ast.Constant) and 'musicai-studio-v2' in x.value.value).replace('export default {render};','window.renderStudio=render;')
errors=[];requests=[]
def handle(req):
    requests.append(req['action']);return bridge.handle(req)
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),headless=True,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
  page=browser.new_page(viewport={'width':1320,'height':900},accept_downloads=True);page.on('pageerror',lambda exc:errors.append(str(exc)))
  page.expose_function('pyHandle',handle);page.set_content('<base href="http://127.0.0.1:8765/"><div id="app" style="width:100%;max-width:1280px;margin:auto"></div>');
  def media_route(route):
   key=route.request.url.rsplit('/',1)[-1]
   if key.startswith('2-'): route.fulfill(status=404,body='blocked');return
   route.fulfill(content_type='audio/wav',body=served[key],headers={'Accept-Ranges':'bytes','Access-Control-Allow-Origin':'*'})
  page.route('http://127.0.0.1:8765/@file/*',media_route);page.add_script_tag(content=js)
  page.evaluate('''initial=>{const data={initial,request:{seq:0},response:{}};const events={};window.data=data;window.cleanup=renderStudio({model:{get:k=>data[k],set:(k,v)=>data[k]=v,on:(k,fn)=>events[k]=fn,off:k=>delete events[k],save_changes:async()=>{data.response=await pyHandle(data.request);events['change:response']?.()}},el:document.querySelector('#app')})}''',bridge.state())
  def wait(action,ok=True):
   page.wait_for_function('''([a,ok])=>window.data.request.action===a&&window.data.response.seq===window.data.request.seq&&window.data.response.ok===ok''',arg=[action,ok],timeout=15000)
  def nav(s):page.get_by_role('navigation').get_by_role('button',name=s,exact=True).click()
  def act(s):
   page.locator(f'[data-act="{s}"]').first.click()
   if s in ('preview','source','preview_source'):
    page.wait_for_function('document.querySelector(".notice").textContent.includes("음원 준비 완료")',timeout=20000)
   else:wait(s)
  assert page.get_by_role('heading',name='Create your sound.').is_visible()
  # Fullscreen is a real browser action: scroll content, not the entire studio.
  def layout_check():
   info=page.evaluate("""()=>{const r=document.querySelector('.musicai-studio-v2'),m=r.querySelector('main'),f=r.querySelector('footer'),b=r.getBoundingClientRect(),p=f.getBoundingClientRect();return {root:b.bottom,footer:p.bottom,top:p.top,viewport:innerHeight,scroll:m.scrollHeight,client:m.clientHeight,overflow:getComputedStyle(m).overflowY,width:r.clientWidth,scrollWidth:r.scrollWidth}}""")
   assert info['footer']<=info['root']+2 and info['root']<=info['viewport']+2 and info['overflow']=='auto' and info['scrollWidth']<=info['width']+2,info
   assert info['client']>0,info
   page.locator('main').evaluate('(e)=>e.scrollTop=e.scrollHeight')
   if info['scroll']>info['client']: assert page.locator('main').evaluate('(e)=>e.scrollTop>0')
   page.locator('[data-act=generate]').scroll_into_view_if_needed();assert page.locator('[data-act=generate]').evaluate('(e)=>e.getBoundingClientRect().bottom<=e.closest("main").getBoundingClientRect().bottom+2')
   assert page.locator('[data-play]').is_visible()
  layout_check();page.locator('main').evaluate('(e)=>e.scrollTop=0')
  page.locator('[data-fullscreen]').click();page.wait_for_function("document.fullscreenElement?.classList.contains('musicai-studio-v2')");layout_check()
  page.locator('[data-fullscreen]').click();page.wait_for_function('!document.fullscreenElement');page.locator('main').evaluate('(e)=>e.scrollTop=0')
  for width,height in [(1024,600),(390,844),(667,375)]:
   page.set_viewport_size({'width':width,'height':height});layout_check()
  page.set_viewport_size({'width':1320,'height':900});page.locator('main').evaluate('(e)=>e.scrollTop=0')
  page.locator('[data-key=prompt]').fill('검사 BGM');page.locator('[data-key=count]').select_option('4');page.locator('[data-key=repeats]').select_option('2');assert page.locator('[data-total]').inner_text()=='8'
  nav('설정');page.locator('[data-key=theme]').select_option('밝은 카드');assert page.locator('.musicai-studio-v2').get_attribute('data-theme')=='light';act('preferences');assert m.preferences['theme']=='밝은 카드'
  nav('음악 생성');assert page.locator('[data-key=prompt]').input_value()=='검사 BGM';act('generate');assert ai_requests[-1]['count']==4 and ai_requests[-1]['repeats']==2 and ai_requests[-1]['guidance_scale']==1.0 and ai_requests[-1]['prompt']=='Playful jazz instrumental background music.' and ai_requests[-1]['prompt_original']=='검사 BGM' and ai_requests[-1]['lyrics']=='[Instrumental]' and translated_calls==['검사 BGM']
  page.wait_for_function('document.querySelector(".bar").getAttribute("aria-valuenow")==="35"');assert page.locator('[data-job-status] progress').evaluate('(e)=>e.value')==35;page.wait_for_function('document.querySelectorAll("main .track").length>0 && document.querySelector(".readytext").textContent==="Engine ready"',timeout=15000);act('preview');page.wait_for_function('document.querySelector("audio").currentTime>0.1');assert 'preview_chunk' not in requests and requests.count('preview')==1 and page.locator('audio').evaluate('(e)=>e.src.includes("/@file/")') and requests.count('preview_fallback')==0;act('preview');assert requests.count('preview')==1
  page.locator('details').last.locator('summary').click();page.locator('[data-key=preset_name]').fill('검사 프리셋');act('preset_save');page.locator('details').last.locator('summary').click();act('preset_load');assert page.locator('[data-key=prompt]').input_value()=='검사 BGM'
  nav('라이브러리');act('scan');assert page.get_by_text('테스트 <b>음원.wav',exact=True).is_visible();assert page.locator('.trackname b').count()==0
  act('preview');page.wait_for_function('document.querySelector("audio").readyState>=1');page.wait_for_function('document.querySelector("audio").currentTime>0.1');assert requests.count('preview_fallback')==1;assert page.locator('audio').evaluate('(e)=>e.src.startsWith("blob:")');nav('음악 편집');assert page.evaluate('!document.querySelector("audio").paused');nav('라이브러리');act('source');nav('음악 편집');page.wait_for_function('document.querySelector("audio").readyState>=1')
  page.locator('[data-key=op]').select_option('trim');page.locator('svg.wave').scroll_into_view_if_needed();box=page.locator('svg.wave').bounding_box();x,y,w=box['x'],box['y'],box['width'];page.mouse.move(x+.25*w,y+25);page.mouse.down();page.mouse.move(x+.5*w,y+25,steps=8);page.mouse.up();a=float(page.locator('[data-key=start]').input_value());b=float(page.locator('[data-key=end]').input_value());assert abs(a-3)<.1 and abs(b-6)<.1,(a,b)
  page.locator('[data-key=start]').fill('2');page.locator('[data-key=start]').press('Tab');page.locator('[data-key=end]').fill('4');page.locator('[data-key=end]').press('Tab');page.locator('[data-clip]').click();page.wait_for_function('document.querySelector("audio").currentTime>2.05');page.wait_for_function('document.querySelector("audio").paused && document.querySelector("audio").currentTime>=4',timeout=5000)
  act('edit');m.gen_thread.join(10);assert m.gen_result['ok'],m.gen_result;assert rt.sf.info(m.gen_result['tracks'][0]['path']).duration==2
  page.locator('[data-status]').click();wait('status');nav('결과 보관함');assert page.locator('.track').count()>=2
  page.locator('[data-act=choose]').first.click();page.locator('[data-key=save_name]').fill('브라우저 편집 결과');act('save');assert fs.exists('MusicAI/outputs/브라우저 편집 결과.wav')
  with page.expect_download(timeout=15000) as download:
   page.locator('[data-act=download]').click();wait('download')
  assert download.value.path().read_bytes()==Path(m.gen_result['tracks'][0]['path']).read_bytes()
  nav('음악 편집');page.locator('[data-upload="1"]').set_input_files(str(fixture.src));page.wait_for_function('document.querySelector(".notice").textContent.includes("음원 준비 완료")');assert bridge.sources[1]['name']==fixture.src.name
  nav('라이브러리');page.locator('[data-act=choose]').first.click();page.locator('[data-key=favorite]').check();page.locator('[data-key=tags]').fill('BGM, jazz');act('catalog');assert m.load_catalog(fs)[source]['favorite']
  nav('음악 생성');page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(150);assert page.evaluate('document.querySelector(".musicai-studio-v2").scrollWidth<=document.querySelector(".musicai-studio-v2").clientWidth+2'),page.evaluate('[document.querySelector(".musicai-studio-v2").scrollWidth,document.querySelector(".musicai-studio-v2").clientWidth]')
  # Backend invalid inputs, duplicate sequence and busy protection.
  last=bridge.last_seq;before=len(ai_requests);assert bridge.handle({'seq':last,'action':'generate','payload':{}})==bridge.reply;assert len(ai_requests)==before
  bad=bridge.handle({'seq':last+1,'action':'preview','payload':{'kind':'library','path':'../../secret.wav'}});assert not bad['ok']
  m.setup_thread=types.SimpleNamespace(is_alive=lambda:True);bad=bridge.handle({'seq':last+2,'action':'generate','payload':{}});assert not bad['ok'];m.setup_thread=None
  assert fixture.src.read_bytes()==fixture.orig;assert not errors,errors
  # English bypass and failed Korean translation never generate silently.
  bridge.start_translation('English only');assert bridge.translation['text']=='English only'
  bridge.translate_korean=lambda text: (_ for _ in ()).throw(RuntimeError('injected translation failure'))
  bridge.start_translation('실패 번역');bridge.translation_thread.join(3);assert bridge.translation['status']=='error'
  assert bridge.translation['source']=='실패 번역' and 'injected' in bridge.translation['error']
  page.evaluate('cleanup()');assert page.locator('.musicai-studio-v2').count()==0;browser.close()
 print('PASS direct media, blocked URL compressed fallback, replay cache, translated generation and visible progress; Chromium + actual Python adapter: navigation, drafts, theme, generation payload (mock AI), preset, library escaping, audio persistence, drag/clip, actual CPU trim, named save, original download, upload, tags, mobile layout, duplicate/busy/path guards, cleanup')
finally:
 m.proc=None;fixture.doCleanups()

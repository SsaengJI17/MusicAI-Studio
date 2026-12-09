from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile, wave, base64, json, math, struct, ast, sys, shutil
with tempfile.TemporaryDirectory() as t:
 root=Path(t); p=root/'sample.wav'
 with wave.open(str(p),'wb') as w:
  w.setparams((1,2,24000,0,'NONE','not compressed'));w.writeframes(b''.join(struct.pack('<h',int(3000*math.sin(i*2*math.pi*440/24000))) for i in range(24000*4)))
 target=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('MusicAI_v16_beta1.py')
 tree=ast.parse(target.read_text());js=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(y,ast.Name) and y.id=='_esm' for y in n.targets)).replace('export default { render };','window.renderWave = render;')
 data=dict(name='<b>Test</b>',duration=4,peaks=[.3]*240,audio_b64=base64.b64encode(p.read_bytes()).decode(),commit=0,selection=[0,0])
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),headless=True,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
  page=browser.new_page(viewport={'width':1000,'height':650}); errors=[];page.on('pageerror',lambda exc:errors.append(str(exc)))
  page.set_content('<div id="app" style="width:920px"></div>');page.add_script_tag(content=js)
  page.evaluate('''data=>{window.data=data;window.saves=0;window.cleanup=renderWave({model:{get:k=>data[k],set:(k,v)=>data[k]=v,save_changes:()=>window.saves++},el:document.querySelector('#app')});}''',data)
  page.wait_for_function('document.querySelector("audio").readyState >= 1')
  assert page.locator('.musicai-wave').inner_text().startswith('<b>Test</b>') and page.locator('.musicai-wave b').count()==0
  box=page.locator('svg').bounding_box(); x,y,w=box['x'],box['y'],box['width']; cy=y+35
  page.mouse.move(x+.25*w,cy);page.mouse.down();page.mouse.move(x+.6*w,cy,steps=8);page.mouse.up()
  page.get_by_role('button',name='편집 구간으로 적용').click(); d=page.evaluate('window.data');assert abs(d['selection'][0]-1)<.02 and abs(d['selection'][1]-2.4)<.02 and d['commit']==1
  assert page.evaluate('window.saves')==1
  page.get_by_role('button',name='구간 재생').click();page.wait_for_function('document.querySelector("audio").currentTime>1.1'); assert float(page.locator('svg line').get_attribute('x1'))>240
  page.wait_for_function('document.querySelector("audio").paused && document.querySelector("audio").currentTime>=2.38',timeout=5000)
  page.get_by_role('button',name='전체 선택').click();page.get_by_role('button',name='편집 구간으로 적용').click();assert page.evaluate('window.data.selection')==[0,4]
  page.get_by_label('시작',exact=True).fill('0.50');page.get_by_label('시작',exact=True).press('Tab');page.get_by_label('끝',exact=True).fill('1.25');page.get_by_label('끝',exact=True).press('Tab');page.get_by_role('button',name='편집 구간으로 적용').click();assert page.evaluate('window.data.selection')==[.5,1.25]
  page.get_by_label('끝',exact=True).fill('9');page.get_by_label('끝',exact=True).press('Tab');assert float(page.get_by_label('끝',exact=True).input_value())==1.25
  page.evaluate('cleanup()'); assert page.locator('.musicai-wave').count()==0 and not errors,errors
  browser.close()
print('PASS Chromium: pointer drag, commit payload, real WAV decode/play, synchronized cursor, clip stop, input bounds, escaping, cleanup')

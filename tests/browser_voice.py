"""End-to-end client playback with a generated TEST-ONLY WAV tone, not a neural voice."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64,re,json,os,io,wave,math,struct
root=Path(__file__).resolve().parents[1]/'www'; cache={}
def module(path):
    if path in cache:return cache[path]
    source=path.read_text()
    if path.name=='app.js':source=source.replace('assets/demo-card.svg','data:image/svg+xml;base64,'+base64.b64encode((root/'assets/demo-card.svg').read_bytes()).decode())
    source=re.sub(r"(from\s*['\"])(\./[^'\"]+)(['\"])",lambda m:m[1]+module(path.parent/m[2])+m[3],source)
    source=re.sub(r"new URL\('\.\./assets/([^']+)',import\.meta\.url\)",lambda m:repr('https://fixture.invalid/assets/'+m[1]),source)
    cache[path]='data:text/javascript;base64,'+base64.b64encode(source.encode()).decode();return cache[path]
html=(root/'index.html').read_text();html=re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S);html=re.sub(r'<link[^>]*>','',html);html=html.replace('</head>','<style>'+(root/'style.css').read_text()+'</style></head>')
# A short low-volume sine wave verifies audio decoding and completion, NOT voice quality.
buf=io.BytesIO()
with wave.open(buf,'wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b''.join(struct.pack('<h',int(1500*math.sin(2*math.pi*400*i/16000))) for i in range(10000)))
fixture=base64.b64encode(buf.getvalue()).decode()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']);page=browser.new_page(viewport={'width':393,'height':852},is_mobile=True,has_touch=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
    page.evaluate('''audio64=>{const storage=new Map([['carddex-settings-v6',JSON.stringify({voice:'rotom',endpoint:'https://stale.example/tts',reportToken:'not-a-voice-token',autoVoice:true})]]);Object.defineProperty(window,'localStorage',{value:{getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v)}});window.voiceRequests=[];window.voiceFail=false;window.fetch=async (input,opts)=>{if(String(input)!=='/api/tts')throw Error('offline fixture '+input);voiceRequests.push({path:String(input),headers:opts.headers,body:JSON.parse(opts.body)});if(voiceFail)return new Response(JSON.stringify({error:'Internal setup detail'}),{status:503,headers:{'Content-Type':'application/json'}});const bytes=Uint8Array.from(atob(audio64),c=>c.charCodeAt(0));return new Response(bytes,{headers:{'Content-Type':'audio/wav'}});};}''',fixture)
    page.evaluate('async url=>{await import(url)}',module(root/'js/app.js'))
    page.locator('[data-tab=settings]').first.click();assert page.locator('#endpoint').count()==0;assert page.locator('#voice option').count()==3
    for n,voice in enumerate(['classic','rotom','kalos'],1):
        page.locator('#voice').select_option(voice);page.locator('#testVoice').click();page.wait_for_function(f'voiceRequests.length==={n}');page.wait_for_function("document.querySelector('#voiceStatusSettings').textContent==='Voice complete'",timeout=5000)
        last=page.evaluate('voiceRequests.at(-1)');assert last['body']['profile']==voice;assert last['body']['language']=='en';assert 'Authorization' not in last['headers']
    page.locator('#testVoice').click();page.wait_for_function("document.querySelector('#voiceStatusSettings').textContent==='Voice complete'",timeout=5000);assert page.evaluate('voiceRequests.length')==3
    page.locator('#language').select_option('sv');page.locator('#testVoice').click();page.wait_for_function('voiceRequests.length===4');page.wait_for_function("document.querySelector('#voiceStatusSettings').textContent==='Uppläsning klar'",timeout=5000);assert page.evaluate('voiceRequests.at(-1).body.language')=='sv'
    page.evaluate('voiceFail=true');page.locator('#voice').select_option('rotom');page.locator('#testVoice').click();page.wait_for_function("document.querySelector('#voiceStatusSettings').textContent.includes('tillfälligt otillgänglig')");assert page.evaluate('voiceRequests.length')==5
    page.evaluate('voiceFail=false');page.locator('#language').select_option('en');page.locator('#homeButton').click();page.locator('#homeDemo').click();page.wait_for_function('voiceRequests.length===6');assert 'Pikachu' in page.evaluate('voiceRequests.at(-1).body.text');page.wait_for_function("document.querySelector('#voiceStatus').textContent==='Voice complete'",timeout=5000);assert not errors,errors
    browser.close();print('Browser voice flow passed: real audio decoding of fixture WAV, three voices, Swedish and English, cache, failure handling, automatic demo narration, stale URL/token ignored. No neural speech tested.')

"""Offline DOM smoke test using the real app JS, mocked network and storage. No camera, no live API.
Chromium in this environment blocks URL navigation, so the modules are imported through data URLs.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import base64,re,json,os
root=Path(__file__).resolve().parents[1]/'www'; cache={}
def module(path):
    if path in cache:return cache[path]
    source=path.read_text();
    if path.name=='app.js':source=source.replace('assets/demo-card.svg','data:image/svg+xml;base64,'+base64.b64encode((root/'assets/demo-card.svg').read_bytes()).decode())
    source=re.sub(r"(from\s*['\"])(\./[^'\"]+)(['\"])",lambda m:m[1]+module(path.parent/m[2])+m[3],source)
    source=re.sub(r"new URL\('\.\./assets/([^']+)',import\.meta\.url\)",lambda m:repr('https://fixture.invalid/assets/'+m[1]),source)
    cache[path]='data:text/javascript;base64,'+base64.b64encode(source.encode()).decode();return cache[path]
html=(root/'index.html').read_text();html=re.sub(r'<script[^>]*>.*?</script>','',html,flags=re.S);html=re.sub(r'<link[^>]*>','',html);html=html.replace('</head>','<style>'+(root/'style.css').read_text().replace('assets/sky.svg','data:image/svg+xml;base64,'+base64.b64encode((root/'assets/sky.svg').read_bytes()).decode())+'</style></head>')
card={'id':'base1-58','name':'Pikachu','localId':'58','hp':40,'types':['Lightning'],'set':{'name':'Base Set','cardCount':{'official':102}},'description':'Fixture species entry.','rarity':'Common','pricing':{'cardmarket':{'trend':2.5,'updated':'2026-01-01'}},'attacks':[{'name':'Gnaw','damage':10}],'variants':{'normal':True}}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':393,'height':852},is_mobile=True,has_touch=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
 page.evaluate('''card=>{const storage=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v)}});window.fetch=async input=>{const u=String(input);let data;if(u.endsWith('/cards'))data=[{id:card.id,name:card.name,localId:card.localId}];else if(u.endsWith('/sets'))data=[];else if(u.includes('/cards/'))data=card;else if(u.includes('frankfurter'))data={rates:{SEK:11}};else if(u.includes('reference-index'))data={version:1,entries:[]};else throw Error('offline test: '+u);return new Response(JSON.stringify(data),{headers:{'Content-Type':'application/json'}});};}''',card)
 page.evaluate('async url=>{await import(url)}',module(root/'js/app.js'))
 assert page.locator('#homeScan').is_visible();assert not page.locator('#camera').is_visible();assert page.locator('#deviceVoice').count()==0;assert page.locator('#voice option').count()==3;assert page.locator('#endpoint').count()==0;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
 page.screenshot(path='/tmp/carddex-v5-home.png');page.locator('#homeDemo').click();page.locator('#cardName').wait_for();page.locator('#cardImage').wait_for();page.wait_for_function("document.querySelector('#cardImage').naturalWidth>0");assert page.locator('#cardName').inner_text()=='Pikachu';assert 'Demo' in page.locator('#prices').inner_text();page.locator('#voiceStatus').wait_for();page.wait_for_timeout(200);assert 'Voice is temporarily unavailable' in page.locator('#voiceStatus').inner_text();page.screenshot(path='/tmp/carddex-v5-profile.png',full_page=True)
 page.locator('#homeButton').click();page.locator('[data-tab=database]').first.click();page.locator('#query').fill('Pikachu 58/102');page.locator('#searchForm button').click();page.locator('#matchList .match').first.wait_for();page.locator('#matchList .match').first.click();page.locator('#prices .price').first.wait_for();page.wait_for_timeout(250);assert '27,50' in page.locator('#prices').inner_text(),page.locator('#prices').inner_text();page.locator('[data-result-tab=attacks]').click();assert 'Gnaw' in page.locator('#attacks').inner_text();page.locator('[data-result-tab=stats]').click();assert '40' in page.locator('#statsData').inner_text();page.locator('[data-result-tab=price]').click();assert page.locator('#prices').is_visible();page.locator('[data-result-tab=info]').click();page.locator('#save').click();page.locator('#homeButton').click();page.locator('[data-tab=collection]').first.click();assert page.locator('#collectionCount').inner_text()=='1';page.get_by_role('button',name='Remove',exact=True).click();assert page.locator('#collectionCount').inner_text()=='0';page.locator('#homeButton').click();page.locator('[data-tab=settings]').first.click();page.locator('#language').select_option('sv');assert page.locator('#settings h1').inner_text()=='Inställningar';page.locator('#language').select_option('en');assert page.locator('#settings h1').inner_text()=='Settings';page.locator('#homeButton').click();
 for w,h in [(320,568),(390,844),(430,932),(1280,900)]:
  page.set_viewport_size({'width':w,'height':h});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(w,h)
 assert not errors,errors;b.close()
 print('Offline browser smoke passed: mobile layout, demo, voice disabled, fixture search, SEK conversion, collection add/remove, language toggle.')

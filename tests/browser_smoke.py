"""Run from repo root while npm start is serving. Uses intercepted fixtures, not live API or OCR."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json, os
root=Path(os.environ.get('SCREENSHOT_DIR','/tmp/carddex-screens')); root.mkdir(parents=True,exist_ok=True)
card={'id':'base1-58','name':'Pikachu','localId':'58','hp':40,'types':['Lightning'],'set':{'name':'Base Set','cardCount':{'official':102}},'description':'Fixture species entry.','rarity':'Common','pricing':{'cardmarket':{'trend':2.5,'updated':'2026-01-01'}},'attacks':[{'name':'Gnaw','damage':10}]}
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox']); context=browser.new_context(viewport={'width':1365,'height':920},service_workers='block'); page=context.new_page();errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
 def route(r):
  u=r.request.url
  if u.endswith('/cards'):r.fulfill(json=[{k:card[k] for k in ('id','name','localId')}])
  elif '/cards/' in u:r.fulfill(json=card)
  else:r.abort()
 page.route('https://api.tcgdex.net/**',route);page.goto('http://localhost:8083');page.locator('h1').first.wait_for();page.screenshot(path=str(root/'desktop.png'));page.locator('#demo').click();page.locator('#cardName').wait_for();assert page.locator('#cardName').inner_text()=='Pikachu';assert 'Demo' in page.locator('#prices').inner_text();page.locator('#reset').click() if page.locator('#reset').is_visible() else None
 page.locator('#query').fill('Pikachu 58/102');page.locator('#searchForm button').click();page.locator('#matchList .match').first.wait_for();page.locator('#matchList .match').first.click();page.locator('#prices .price').first.wait_for();assert page.locator('#prices').inner_text();page.locator('#save').click();page.locator('#desktopNav [data-tab=collection]').click();assert page.locator('#collectionCount').inner_text()=='1';page.reload();page.locator('#desktopNav [data-tab=collection]').click();assert page.locator('#collectionCount').inner_text()=='1';page.get_by_role('button',name='Remove',exact=True).click();assert page.locator('#collectionCount').inner_text()=='0';page.locator('#desktopNav [data-tab=settings]').click();assert not page.locator('#deviceVoice').is_checked();assert not errors,errors
 # Exercise real image descriptor code on synthetic canvases (not physical cards).
 result=page.evaluate('''async()=>{const {descriptor}=await import('/js/vision.js');const {cosine}=await import('/js/core.js');const c=document.createElement('canvas');c.width=63;c.height=88;const x=c.getContext('2d');x.fillStyle='red';x.fillRect(0,0,63,88);x.fillStyle='blue';x.fillRect(0,0,30,44);const a=descriptor(c);x.fillStyle='green';x.fillRect(0,0,63,88);const b=descriptor(c);return [cosine(a,a),cosine(a,b)]}''');assert result[0]>.999 and result[1]<.9,result
 mobile=browser.new_page(viewport={'width':393,'height':852},device_scale_factor=2,is_mobile=True,has_touch=True);mobile.goto('http://localhost:8083');mobile.screenshot(path=str(root/'mobile.png'));assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth');mobile.locator('#demo').click();mobile.locator('#cardName').wait_for();mobile.locator('#result').scroll_into_view_if_needed();mobile.screenshot(path=str(root/'mobile-profile.png'),full_page=True);browser.close()
 print('Browser smoke: desktop/mobile render, demo, mocked search, price, collection persistence/removal, settings and synthetic visual descriptor passed.')

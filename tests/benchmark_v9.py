"""Measure end-to-end exact TCGdex card ID accuracy using unseen labelled photos.
Use a deployed HTTPS beta URL (or localhost). No voice generation or report upload.
Manifest: JSON list of {image: path relative to manifest, id: canonical TCGdex ID,
language: 'en' or 'ja'}. Include difficult similar-art and different-set cards.
"""
import argparse,json,time
from pathlib import Path
from playwright.sync_api import sync_playwright,TimeoutError as PWTimeout

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--url',required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output',type=Path,default=Path('private-benchmark-v9.json'));a=p.parse_args();rows=json.loads(a.manifest.read_text());out=[]
 if not rows:raise ValueError('Empty benchmark')
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True);ctx=browser.new_context(viewport={'width':393,'height':852},is_mobile=True,has_touch=True)
  for row in rows:
   if row.get('language','en') not in ('en','ja') or not row.get('id'):raise ValueError('Each photo requires canonical TCGdex ID and language')
   path=(a.manifest.parent/row['image']).resolve();page=ctx.new_page();start=time.monotonic();result=None;status='abstained'
   # Disable voice locally to avoid any provider credits during this benchmark.
   prefs=json.dumps({'autoVoice':False,'cardLanguage':row.get('language','en'),'neural':True,'visionV9':True,'language':'en'})
   page.add_init_script('localStorage.setItem("carddex-settings-v8",'+json.dumps(prefs)+');')
   try:
    page.goto(a.url,wait_until='domcontentloaded',timeout=45000);page.locator('#homeScan').click(timeout=15000);page.locator('#file').set_input_files(str(path));page.wait_for_function("document.body.dataset.screen==='analysis'||document.body.dataset.screen==='result'",timeout=15000)
    page.wait_for_function("document.body.dataset.screen==='result'||(document.body.dataset.screen==='scan'&&!document.querySelector('#retrySaved').hidden)",timeout=180000)
    if page.locator('#result').is_visible():result=page.locator('#result').get_attribute('data-card-id');status='correct' if result==row['id'] else 'incorrect'
   except PWTimeout:status='timeout_or_no_capture'
   except Exception as e:status='error';print(str(e)[:200])
   finally:
    try:diagnostics=page.locator('#diagnostics').text_content(timeout=1000)
    except Exception:diagnostics=None
    page.close()
   record={'image':row['image'],'expected':row['id'],'result':result,'status':status,'seconds':round(time.monotonic()-start,2),'diagnostics':diagnostics};out.append(record);print({k:v for k,v in record.items() if k!='diagnostics'},flush=True)
  browser.close()
 n=len(out);ok=sum(r['status']=='correct' for r in out);wrong=sum(r['status']=='incorrect' for r in out);summary={'photos':n,'distinct_cards':len({(r.get('language','en'),r['id']) for r in rows}),'correct':ok,'incorrect':wrong,'other':n-ok-wrong,'automatic_exact_accuracy':ok/n,'accuracy_on_accepted_only':ok/(ok+wrong) if ok+wrong else None,'target_met':ok/n>=.8}
 a.output.write_text(json.dumps({'summary':summary,'results':out},indent=2));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()

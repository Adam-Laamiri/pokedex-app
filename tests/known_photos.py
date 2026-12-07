"""Optional evaluation on the user's private photographs (not distributed).
Nine reference images are reused in this sanity check; two Tauros photos are held out.
No live OCR, camera or external catalogue verification is asserted.
"""
from pathlib import Path
import sys,base64,json,re
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]/'www';folder=Path(sys.argv[1]);fs=sorted([f for f in folder.iterdir() if f.suffix.lower() in ('.jpg','.jpeg','.png','.webp')]);known=json.loads((root/'assets/known-cards.json').read_text());source='\n'.join(re.sub(r'^import .*?;\s*','', (root/'js'/file).read_text(),flags=re.M).replace('export ','').replace('import.meta.url', '"https://fixture.invalid/known.js"') for file in ('core.js','geometry.js','known.js')); results=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=b.new_page();page.set_content('<html></html>');page.evaluate(source+';window.testKnown={detectCard,rectify,knownMatches,knownMatch};')
 for f in fs:
  data='data:image/'+('webp' if f.suffix=='.webp' else ('png' if f.suffix=='.png' else 'jpeg'))+';base64,'+base64.b64encode(f.read_bytes()).decode();r=page.evaluate('''async ({data,known})=>{const i=new Image();i.src=data;await i.decode();const d=window.testKnown.detectCard(i);if(!d)return {detected:false};const entries=known.entries.map(e=>({...e,v:Float32Array.from(atob(e.vector),c=>{const n=c.charCodeAt(0);return (n>127?n-256:n)/63;})}));const a=window.testKnown.knownMatches(window.testKnown.rectify(i,d),entries);const hit=window.testKnown.knownMatch(a,{});return {detected:true,top:a[0]?.card.name,score:a[0]?.score,margin:a[0]?.score-a[1]?.score,automatic:hit?.card.name||null}}''',{'data':data,'known':known});r['file']=f.name;r['holdout']=f.name in ('IMG_0623.webp','IMG_0624.webp');results.append(r);print(r,flush=True)
 b.close()

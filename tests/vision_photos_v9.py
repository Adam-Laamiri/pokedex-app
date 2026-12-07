"""Private-photo sanity check. Nine reference photos (same as prior versions), two
independent Tauros views. Tests actual geometric and pixel retrieval only, NOT
neural inference, OCR, live catalogue or end-to-end exact edition accuracy.
Usage: python tests/vision_photos_v9.py /path/to/private/photos
"""
from pathlib import Path
import sys,base64,re,json,os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]/'www/js';folder=Path(sys.argv[1]);
labels={'IMG_0620.webp':'Pawmi','IMG_0621.webp':'Tauros','IMG_0622.webp':'Miraidon','IMG_0623.webp':'Tauros','IMG_0624.webp':'Tauros','IMG_0625.webp':'Pikachu','IMG_0626.webp':'Mewtwo','IMG_0627.webp':'Lycanroc','IMG_0628.webp':'Jirachi ex','IMG_0629.webp':'Eevee','0517c8b9-90bc-4e47-9d65-2c99c135a8e4 (1).jpg':'Magikarp'}
source='\n'.join(re.sub(r'import[^;]*;','', (root/f).read_text()).replace('export ','').replace('import.meta.url','"https://fixture.invalid"') for f in ('core.js','geometry.js','vision.js'))
# geometry.js and vision.js share the name `crop` only in vision; no external model loaded.
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content('<html></html>');page.evaluate(source+';window.v9={detectCard,rectify,flip,descriptor,alignmentQuery,alignedSimilarity,cosine};window.ref={};window.query={};')
    for name,label in labels.items():
        path=folder/name;data='data:image/'+('webp' if name.endswith('.webp') else 'jpeg')+';base64,'+base64.b64encode(path.read_bytes()).decode();result=page.evaluate('''async ({name,label,data,hold})=>{const im=new Image();im.src=data;await im.decode();const d=v9.detectCard(im);if(!d)return false;const c=v9.rectify(im,d);window.query[name]={label,c};if(!hold)window.ref[label]=c;return true;}''',{'name':name,'label':label,'data':data,'hold':name in ('IMG_0623.webp','IMG_0624.webp')});print(name,'detected' if result else 'no card')
    result=page.evaluate('''()=>Object.entries(query).map(([name,{c,label}])=>{const rev=v9.flip(c),q=v9.descriptor(c),qr=v9.descriptor(rev),a=v9.alignmentQuery(c),ar=v9.alignmentQuery(rev);const scores=Object.entries(ref).map(([id,r])=>{const d=v9.descriptor(r);return {id,old:Math.max(v9.cosine(q,d),v9.cosine(qr,d)),new:Math.max(v9.cosine(q,d),v9.cosine(qr,d),v9.alignedSimilarity(a,r),v9.alignedSimilarity(ar,r))};});return {name,label,old:scores.slice().sort((x,y)=>y.old-x.old)[0],new:scores.slice().sort((x,y)=>y.new-x.new)[0]};})''');b.close()
for r in result:print(r)
print('Ranked correct:',sum(r['new']['id']==r['label'] for r in result),'/',len(labels),'(undetected counted as failure)')
print('Held-out Tauros correct:',sum(r['name'] in ('IMG_0623.webp','IMG_0624.webp') and r['new']['id']==r['label'] for r in result),'/ 2')

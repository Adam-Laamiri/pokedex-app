"""Private-photo numeric recognition benchmark, no external calls or voice charges.
Requires Python, Playwright, Chromium and native Tesseract 5.5 (eng data).
Uses real browser geometry, JS preprocessing, shipped neural weights and parser.
Native OCR is used instead of the CDN WASM worker. Two known upside-down inputs
are normalized for this field-only test; camera/orientation detection, full card
identification, and live TCGdex matching are NOT measured.
Usage: python tests/field_photos_v10.py /path/to/private/photos
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import subprocess,os,base64,re,json,sys
root=Path(__file__).resolve().parents[1]/'www/js';folder=Path(sys.argv[1])
expected={'IMG_0620.webp':(60,['37','103'],True),'IMG_0621.webp':(130,['77','103'],False),'IMG_0622.webp':(120,['42','103'],True),'IMG_0623.webp':(130,['77','103'],False),'IMG_0624.webp':(130,['77','103'],False),'IMG_0625.webp':(50,['31','128'],False),'IMG_0626.webp':(130,['104'],False),'IMG_0627.webp':(130,['138','128'],False),'IMG_0628.webp':(160,['102','128'],False),'IMG_0629.webp':(70,['116','128'],False),'0517c8b9-90bc-4e47-9d65-2c99c135a8e4 (1).jpg':(30,['165','108'],False)}
source='\n'.join(re.sub(r'^import[^;]*;','', (root/f).read_text(),flags=re.M).replace('export ','').replace('import.meta.url','"https://fixture.invalid/js/field-ocr.js"') for f in ('core.js','geometry.js','field-ocr.js'))
def ocr(d,mode,white):
 return subprocess.run(['tesseract','stdin','stdout','--psm',str(mode),'-c','tessedit_char_whitelist='+white,'-c','user_defined_dpi=300'],input=base64.b64decode(d.split(',')[1]),capture_output=True,env={**os.environ,'OMP_THREAD_LIMIT':'1'},timeout=12).stdout.decode()
results={}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content('<html></html>');page.expose_function('nativeOCR',ocr);page.evaluate(source+';window.fieldTest={detectCard,refineCard,rectify,flip,readNumericFields};void 0;');page.evaluate('m=>{window.model=m}',json.loads((root.parent/'assets/digit-model-v10.json').read_text()))
 for name,(hp,number,reverse) in expected.items():
  f=folder/name;data='data:image/'+('webp' if f.suffix=='.webp' else 'jpeg')+';base64,'+base64.b64encode(f.read_bytes()).decode();r=page.evaluate('''async ({data,reverse})=>{let i=new Image();i.src=data;await i.decode();const {detectCard,refineCard,rectify,flip,readNumericFields}=window.fieldTest;let d=detectCard(i);if(!d)return {hp:null,number:null};let c=rectify(i,refineCard(i,d),.025);if(reverse)c=flip(c);return await readNumericFields(c,(c,psm,white)=>nativeOCR(c.toDataURL(),psm,white),{model:window.model});}''',{'data':data,'reverse':reverse});results[name]={'hp':r['hp'],'number':r['number'],'hpCorrect':r['hp']==hp,'numberCorrect':r['number']==number};print(name,results[name],flush=True)
 b.close()
print('HP:',sum(x['hpCorrect'] for x in results.values()),'/',len(expected));print('Collector:',sum(x['numberCorrect'] for x in results.values()),'/',len(expected));print('Both:',sum(x['hpCorrect'] and x['numberCorrect'] for x in results.values()),'/',len(expected))

from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image,ImageDraw
import base64,io,json
import sys
root=Path(__file__).resolve().parents[1]/'www'; folder=Path(sys.argv[1]);fs=sorted([f for f in folder.iterdir() if f.suffix.lower() in ('.jpg','.jpeg','.png','.webp')]); out=[]; results={}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); page=b.new_page(); page.set_content('<html></html>');page.evaluate((root/'js/geometry.js').read_text().replace('export ','')+';window.geom={detectCard,rectify};')
 for f in fs:
  data='data:image/'+('webp' if f.suffix=='.webp' else ('png' if f.suffix=='.png' else 'jpeg'))+';base64,'+base64.b64encode(f.read_bytes()).decode(); r=page.evaluate('''async data=>{const {detectCard,rectify}=window.geom;const i=new Image();i.src=data;await i.decode();const t=performance.now(),d=detectCard(i);return {d,ms:performance.now()-t,rect:d?rectify(i,d).toDataURL('image/jpeg',.8):null}}''',data); results[f.name]={'d':r['d'],'ms':r['ms']}; print(f.name,r['d'],round(r['ms']),flush=True); im=Image.open(io.BytesIO(base64.b64decode(r['rect'].split(',')[1]))) if r['rect'] else Image.open(f);im.thumbnail((150,210)); out.append((f.name,im.copy()))
 b.close()
mont=Image.new('RGB',(6*170,((len(out)+5)//6)*240),'#222');d=ImageDraw.Draw(mont)
for i,(name,im) in enumerate(out): x=i%6*170;y=i//6*240;mont.paste(im,(x,y));d.text((x,y+212),name[:18],fill='white')
mont.save('geometry-preview.jpg');Path('geometry-results.json').write_text(json.dumps(results,indent=2))

"""Real browser image descriptors + simulated image server/neural model. No live API or mobile timing claims."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw
import io,os,base64,re
root=Path(__file__).resolve().parents[1]/'www'
im=Image.new('RGB',(252,352),'#dfcb89');d=ImageDraw.Draw(im);d.rectangle((20,40,232,210),fill='#4e8cab');d.ellipse((70,65,190,195),fill='#edb234');d.text((20,15),'Pawmi 60 HP',fill='black');d.text((20,315),'037/103',fill='black');buf=io.BytesIO();im.save(buf,format='PNG');png=buf.getvalue()
# Data URL modules match the other browser tests in this restricted environment.
modules={}
def module(path):
 if path in modules:return modules[path]
 source=path.read_text()
 if path.name=='vision.js':
  source=source.replace('i.src=url;', 'window.fixtureDownloads++;i.src=window.fixtureImage;')
  start=source.index('const scripts=new Map();');end=source.index('let worker=',start)
  source=source[:start]+'const script=async()=>{};\n'+source[end:]
 source=re.sub(r"(from\s*['\"])(\./[^'\"]+)(['\"])",lambda m:m[1]+module(path.parent/m[2])+m[3],source)
 modules[path]='data:text/javascript;base64,'+base64.b64encode(source.encode()).decode();return modules[path]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox']);page=b.new_page();page.set_content('<html></html>')
 page.evaluate("data=>{window.fixtureImage=data;window.fixtureDownloads=0;window.tf={ready:async()=>{}};window.mobilenet={load:async()=>({infer:()=>({data:async()=>new Float32Array([1,2,3,4]),dispose:()=>{}})})};}",'data:image/png;base64,'+base64.b64encode(png).decode())
 result=page.evaluate('''async urls=>{const v=await import(urls[0]),g=await import(urls[1]),c=await import(urls[2]);const im=new Image();im.crossOrigin='anonymous';im.src=window.fixtureImage;await im.decode();const source=v.crop(im,0,0,im.width,im.height);const reference=v.crop(im,0,0,im.width,im.height);const reverse=g.flip(source);const expected=Math.max(c.cosine(v.descriptor(source),v.descriptor(reference)),v.alignedSimilarity(v.alignmentQuery(source),reference),c.cosine(v.descriptor(reverse),v.descriptor(reference)),v.alignedSimilarity(v.alignmentQuery(reverse),reference));const items=Array.from({length:6},(_,i)=>({card:{id:'fixture-'+i,image:'https://assets.tcgdex.net/card'+i}}));const signal=new AbortController().signal;await v.warmNeuralModel();const a=await v.visualRank(source,items,{signal});const b=await v.visualRank(source,items,{signal});return {expected,a:a.items.map(x=>[x.visual,x.deep]),b:b.items.map(x=>[x.visual,x.deep]),hits:b.cacheHits,neural:b.neuralUsed,downloads:window.fixtureDownloads};}''',[module(root/'js'/x) for x in ['vision.js','geometry.js','core.js']])
 assert result['hits']==6 and result['downloads']==6,result
 assert result['a']==result['b'] and result['neural'],result
 assert all(abs(x[0]-result['expected'])<1e-10 for x in result['a']),result
 print('Browser verification: six reference downloads on first pass, zero on repeat; identical pixel/neural fixture scores; original descriptor comparison preserved.')
 b.close()

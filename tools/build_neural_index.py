"""Build CardDex's MobileNet index from an authorized manifest, using the exact
browser model and preprocessing used by the app. Requires Playwright + numpy.
Optionally train a diagonal metric from synthetic camera variations and validate
on separate card IDs. Do not treat synthetic scores as real-world accuracy.
"""
import argparse,base64,functools,http.server,json,random,threading,urllib.parse
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
from train_vision_metric import fit_metric
ROOT=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--language',choices=['en','ja'],required=True);p.add_argument('--out',type=Path,default=Path('candidate/vision-index'));p.add_argument('--train-sample',type=int,default=400);p.add_argument('--rights-confirmed',action='store_true');a=p.parse_args()
    if not a.rights_confirmed:p.error('Verify image-use rights before indexing/training.')
    mpath=a.manifest.resolve();rows=json.loads(mpath.read_text());rows=[r for r in rows if r.get('language')==a.language]
    if not rows:p.error('No authorized images in manifest')
    folder=a.out/a.language;folder.mkdir(parents=True,exist_ok=True)
    if folder.resolve().is_relative_to((ROOT/'www').resolve()):p.error('Build into a candidate directory, not the live app')
    selected=set(random.Random(90210).sample(range(len(rows)),min(max(a.train_sample,0),len(rows))))
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)));threading.Thread(target=srv.serve_forever,daemon=True).start()
    entries=[];embs=[];aug=[];labels=[];failed=[]
    try:
      with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,args=['--no-sandbox']);page=browser.new_page();page.set_default_timeout(120000)
        # A same-origin HTML document, without starting the main CardDex app.
        page.route('**/builder.html',lambda route:route.fulfill(content_type='text/html',body='<html><head></head><body></body></html>'))
        page.goto(f'http://127.0.0.1:{srv.server_port}/builder.html');model=page.evaluate("async()=>{window.vision=await import('/www/js/vision.js');window.ix=await import('/www/js/neural-index.js');return window.ix.MODEL_ID;}")
        for i,row in enumerate(rows):
          try:
            path=(mpath.parent/row['image']).resolve();data=base64.b64encode(path.read_bytes()).decode();mime='image/jpeg' if path.suffix.lower() in ('.jpg','.jpeg') else 'image/webp' if path.suffix.lower()=='.webp' else 'image/png'
            result=page.evaluate('''async ({data,train})=>{const im=new Image();im.src=data;await im.decode();const base=await vision.neuralEmbedding(im),vec=ix.quantize(base);const augmented=[];if(train){for(let k=0;k<2;k++){const c=document.createElement('canvas');c.width=756;c.height=1056;const x=c.getContext('2d');x.fillStyle='#777';x.fillRect(0,0,c.width,c.height);x.translate(378,528);x.rotate(k===0?.025:-.045);x.filter=k===0?'brightness(.76) contrast(.88) blur(1px)':'brightness(1.13) contrast(.91) blur(.65px)';x.drawImage(im,-378+(k===0?5:-9),-528,756,1056);x.filter='none';if(k===1){const g=x.createLinearGradient(-350,-400,320,460);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.48,'rgba(255,255,255,.26)');g.addColorStop(.7,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(-378,-528,756,1056);}augmented.push(await vision.neuralEmbedding(c));}}return {vector:ix.encodeVector(vec),augmented};}''',{'data':f'data:{mime};base64,{data}','train':i in selected})
            v=np.frombuffer(base64.b64decode(result['vector']),dtype=np.int8).astype(np.float32);idx=len(entries)
            if embs and len(v)!=len(embs[0]):raise ValueError('Embedding dimension changed')
            entries.append({'id':row['id'],'vector':result['vector']});embs.append(v)
            for x in result['augmented']:aug.append(x);labels.append(idx)
          except Exception as e:
            failed.append({'id':row.get('id'),'error':str(e)[:200]})
            if not entries and len(failed)>=3:raise RuntimeError('Model or inputs unavailable; aborting rather than writing empty index') from e
          if (i+1)%50==0:print(f'{i+1}/{len(rows)} embeddings',flush=True)
        browser.close()
    finally:srv.shutdown()
    if not entries:raise RuntimeError('No embeddings generated')
    if len({r['id'] for r in entries})!=len(entries):raise ValueError('Duplicate IDs in source manifest')
    weights,training=fit_metric(np.array(embs),np.array(aug),labels) if aug else (None,{'reason':'Training disabled'})
    shards=[]
    for i in range(0,len(entries),800):
        name=f'part-{i//800:04}.json';(folder/name).write_text(json.dumps(entries[i:i+800],separators=(',',':')));shards.append(name)
    meta={'version':1,'model':model,'language':a.language,'dimension':len(embs[0]),'count':len(entries),'coverage':{'source_manifest_count':len(rows),'embedding_failures':len(failed)},'shards':shards,'metric':weights}
    (folder/'manifest.json').write_text(json.dumps(meta,separators=(',',':')));(a.out/f'training-{a.language}.json').write_text(json.dumps(training,indent=2));(a.out/f'failed-neural-{a.language}.json').write_text(json.dumps(failed,indent=2));print(json.dumps({'count':len(entries),'failed':len(failed),'training':training},indent=2))
if __name__=='__main__':main()

"""Compile a versioned visual nearest-neighbour index from authorized images and explicitly approved reports.
No network calls. Requires Pillow. Manifest is a JSON list: {id, language, image} with image paths relative to manifest.
Report approval file is a JSON array of report UUIDs checked by the owner against a trusted reference.
"""
import argparse,base64,json,math,io,os
from pathlib import Path
from PIL import Image,ImageOps
Image.MAX_IMAGE_PIXELS=20_000_000

def vector(im):
    im=ImageOps.exif_transpose(im).convert('RGB').resize((12,16),Image.Resampling.BOX)
    rgb=list(im.getdata()); avg=sum(sum(p)/3 for p in rgb)/192
    v=[]
    for r,g,b in rgb:v.extend((( (r+g+b)/3-avg)/128,(r-g)/255,(b-g)/255))
    return base64.b64encode(bytes(round(max(-127,min(127,x*63)))%256 for x in v)).decode()

def valid_id(s):return isinstance(s,str) and 0<len(s)<=100 and all(c.isalnum() or c in '-_.' for c in s)
def entry(id,lang,im):
    if not valid_id(id) or lang not in ('en','ja'):raise ValueError('Invalid card id or language')
    return {'id':id,'language':lang,'vector':vector(im)}

def compile_index(manifest,reports,approved,out,base=None):
    rows=[]
    if base:
        old=json.loads(base.read_text(encoding="utf-8"));
        if old.get("version")!=1: raise ValueError("Invalid base index")
        rows.extend(old.get("entries",[]))
    if manifest:
        for m in json.loads(manifest.read_text(encoding='utf-8')):
            with Image.open(manifest.parent/m['image']) as im:rows.append(entry(m['id'],m.get('language','en'),im))
    if reports:
        if not approved:raise ValueError('Explicit approval list required for reports')
        ids=set(json.loads(approved.read_text(encoding='utf-8')))
        for r in json.loads(reports.read_text(encoding='utf-8')):
            if r.get('id') not in ids or r.get('consent') is not True:continue
            raw=r['image'];prefix='data:image/jpeg;base64,'
            if not isinstance(raw,str) or not raw.startswith(prefix) or len(raw)>1_500_000:raise ValueError('Invalid approved report image')
            blob=base64.b64decode(raw[len(prefix):],validate=True)
            with Image.open(io.BytesIO(blob)) as im:
                if im.format!='JPEG':raise ValueError('Not a JPEG')
                c=r['correct'];rows.append(entry(c['id'],c.get('language','en'),im))
    unique=list({(r['language'],r['id'],r['vector']):r for r in rows}.values())
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps({'version':1,'entries':unique},separators=(',',':')),encoding='utf-8');os.replace(tmp,out)
    print(f'{len(unique)} reference vectors, {len(set((r["language"],r["id"]) for r in unique))} unique card IDs')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path);p.add_argument('--reports',type=Path);p.add_argument('--approved',type=Path);p.add_argument('--out',type=Path,default=Path('www/assets/reference-index.json'));p.add_argument('--base',type=Path);a=p.parse_args();compile_index(a.manifest,a.reports,a.approved,a.out,a.base)

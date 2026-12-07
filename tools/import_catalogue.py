"""Build a private CardDex reference manifest from a catalogue image list you are permitted to use.
Requires Pillow. Run with --rights-confirmed only after reviewing source terms and artwork rights.
Network access is required. Failed downloads are reported, not silently counted as success.
"""
import argparse,json,urllib.request,time,io,os,re
from pathlib import Path
from PIL import Image

def fetch(url,cap):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CardDex-reference-builder/5.0'}),timeout=25) as r:
        data=r.read(cap+1)
    if len(data)>cap: raise ValueError('Response too large')
    return data

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--language',choices=['en','ja'],default='en');p.add_argument('--directory',type=Path,default=Path('private-reference'));p.add_argument('--limit',type=int,default=200);p.add_argument('--rights-confirmed',action='store_true');p.add_argument('--ids',type=Path,help='Optional JSON array of allowed card IDs');a=p.parse_args()
    if not a.rights_confirmed:p.error('Confirm rights first. A public URL is not permission to train or redistribute.')
    if a.limit<0:p.error('Nonnegative limit required (0 = all)')
    a.directory.mkdir(parents=True,exist_ok=True);imgs=a.directory/'images';imgs.mkdir(exist_ok=True)
    cards=json.loads(fetch(f'https://api.tcgdex.net/v2/{a.language}/cards',35_000_000));ids=set(json.loads(a.ids.read_text())) if a.ids else None
    eligible=[c for c in cards if (ids is None or c['id'] in ids) and isinstance(c.get('image'),str) and c['image'].startswith('https://assets.tcgdex.net/') and re.fullmatch(r'[A-Za-z0-9_.-]+',c['id']) and c['id'] not in ('.','..')];eligible=eligible[:a.limit] if a.limit else eligible;rows=[];failed=[]
    for i,c in enumerate(eligible,1):
        target=imgs/f"{a.language}-{c['id']}.png"
        try:
            if not target.exists():
                raw=fetch(c['image']+'/low.png',4_000_000)
                with Image.open(io.BytesIO(raw)) as im:
                    im.load();im.convert('RGB').save(target)
                time.sleep(.15)
            with Image.open(target) as im:im.verify()
            rows.append({'id':c['id'],'language':a.language,'image':str(target.relative_to(a.directory))})
        except Exception as e:failed.append({'id':c['id'],'error':str(e)[:160]})
        if i%50==0:print(f'{i}/{len(eligible)} processed',flush=True)
    (a.directory/f'manifest-{a.language}.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));(a.directory/f'failed-{a.language}.json').write_text(json.dumps(failed,indent=2));print(f'{len(rows)} downloaded/cached; {len(failed)} failed. Review failures before building index.')
if __name__=='__main__':main()

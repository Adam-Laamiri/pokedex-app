"""Merge only owner-approved report exemplars, test a private held-out manifest, then publish atomically.
The model is nearest-neighbour retrieval, not a CNN. Use independent photographs (different sessions
and physical copies when possible). Do not use any evaluation photo in training or the base index.
"""
import argparse,base64,json,math,os,tempfile
from pathlib import Path
from PIL import Image,ImageOps
from build_reference import compile_index,vector

def decode(v):return [(x if x<128 else x-256)/63 for x in base64.b64decode(v,validate=True)]
def cosine(a,b):
    z=math.sqrt(sum(x*x for x in a)*sum(x*x for x in b));return sum(x*y for x,y in zip(a,b))/z if z else 0

def evaluate(index,manifest):
    entries=[(e['id'],e['language'],decode(e['vector'])) for e in index['entries']];tests=json.loads(manifest.read_text());correct=wrong=abstain=0
    for t in tests:
        with Image.open(manifest.parent/t['image']) as im:
            im=ImageOps.exif_transpose(im);a=decode(vector(im));b=decode(vector(im.rotate(180)));scores={}
            for id,lang,v in entries:
                if lang!=t.get('language','en'):continue
                scores[id]=max(scores.get(id,-1),cosine(a,v),cosine(b,v))
        ranked=sorted(scores.items(),key=lambda x:x[1],reverse=True)
        if not ranked or ranked[0][1]<.84 or (len(ranked)>1 and ranked[0][1]-ranked[1][1]<.06):abstain+=1
        elif ranked[0][0]==t['id']:correct+=1
        else:wrong+=1
    return {'correct':correct,'wrong':wrong,'abstain':abstain,'total':len(tests)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reports',type=Path,required=True);p.add_argument('--holdout',type=Path,required=True);p.add_argument('--index',type=Path,default=Path('www/assets/reference-index.json'));p.add_argument('--min-examples',type=int,default=10);a=p.parse_args()
    reports=json.loads(a.reports.read_text());approved=[r['id'] for r in reports if r.get('status')=='approved' and r.get('consent') is True];base=json.loads(a.index.read_text()) if a.index.exists() else {'version':1,'entries':[]}
    if not approved:p.error('No approved, consented examples')
    before=evaluate(base,a.holdout)
    if before['total']<a.min_examples:p.error('Not enough independent holdout photos')
    with tempfile.TemporaryDirectory() as tmp:
        ids=Path(tmp)/'ids.json';ids.write_text(json.dumps(approved));candidate=Path(tmp)/'candidate.json';compile_index(None,a.reports,ids,candidate,a.index if a.index.exists() else None);new=json.loads(candidate.read_text());after=evaluate(new,a.holdout);print(json.dumps({'before':before,'after':after},indent=2));
        if after['wrong']>before['wrong'] or after['correct']<=before['correct']:raise SystemExit('Rejected: false matches increased or no improvement measured. Old index retained.')
        dest=a.index.with_suffix('.tmp');dest.write_text(candidate.read_text());os.replace(dest,a.index);print('Candidate index accepted locally. Run full scanner regression and redeploy to publish.')
if __name__=='__main__':main()

import {numberNorm,norm,textRank,rankWithDetails} from './core.js';
import {automaticMatch} from './decision.js';
// Retrieval lanes are independent: a wrong OCR string cannot evict the image shortlist.
export function shortlist(cards,fields,visualHits=[],limit=48){
 const byId=new Map(cards.map(c=>[c.id,c]));const text=textRank(cards,fields,false);const textMap=new Map(text.map(x=>[x.card.id,x]));const hits=new Map(visualHits.map(h=>[h.id,h]));
 const make=c=>{const t=textMap.get(c.id)||{card:c,nameScore:0,numMatch:!!fields.number?.[0]&&numberNorm(c.localId)===numberNorm(fields.number[0]),preTotal:0,textScore:0,eligible:true};return {...t,indexScore:hits.get(c.id)?.score??null,indexNeural:hits.get(c.id)?.neural??null};};
 const rows=new Map();const add=c=>{if(c&&rows.size<limit&&!rows.has(c.id))rows.set(c.id,make(c));};
 for(const h of visualHits.filter(h=>Number.isFinite(h.neural)).sort((a,b)=>b.neural-a.neural).slice(0,12))add(byId.get(h.id));
 for(const h of visualHits.filter(h=>Number.isFinite(h.legacy)).sort((a,b)=>b.legacy-a.legacy).slice(0,8))add(byId.get(h.id));
 for(const h of visualHits.slice(0,20)){if(rows.size>=20)break;add(byId.get(h.id));}
 for(const t of text.filter(x=>x.numMatch&&x.nameScore>=.78).slice(0,16))add(t.card);
 // A readable name is a strong retrieval signal. Do not spend most slots on unrelated cards sharing a number.
 for(const t of text.filter(x=>x.nameScore>=.98))add(t.card);
 for(const t of text.filter(x=>x.numMatch).slice(0,12))add(t.card);
 for(const t of text.filter(x=>x.nameScore>=.78).slice(0,16))add(t.card);
 for(const t of text)add(t.card);
 return [...rows.values()];
}
export function combineHits(legacy,neural){const m=new Map();for(const x of legacy)m.set(x.id,{...x,legacy:x.score,neural:null});for(const x of neural){const old=m.get(x.id);m.set(x.id,{...old,...x,legacy:old?.legacy??null,neural:x.score,score:old?Math.max(old.score,x.score):x.score});}return [...m.values()].sort((a,b)=>{const aBoth=a.legacy!=null&&a.neural!=null,bBoth=b.legacy!=null&&b.neural!=null;return (b.score+(bBoth?.015:0))-(a.score+(aBoth?.015:0));});}
// Scores are similarities, not calibrated probabilities. Never treat artwork-only
// match as confirmation of an exact printing when independent evidence is absent.
export function visualEvidence(x){const v=Number.isFinite(x.visual)?x.visual:-1,d=Number.isFinite(x.deep)?x.deep:-1;return v<0?-1:d<0?v:.74*v+.26*d;}
export function editionScore(x){const v=visualEvidence(x);return (v<0?0:Math.max(0,v)*12)+(x.nameScore>=.78?x.nameScore*2:0)+(x.numMatch?3:0)+(x.totalMatch?2:0)+(x.hpMatch?1:0);}
export function decideEdition(items,fields,{catalogueComplete=true,unseenRivals=false,imageOnlyId=null}={}){
 if(!catalogueComplete||!items.length||unseenRivals)return null;
 const sorted=items.slice().sort((a,b)=>editionScore(b)-editionScore(a));const a=sorted[0],v=visualEvidence(a);if(v<0)return null;
 const num=!!fields.number?.[0],total=!!fields.number?.[1],hp=!!fields.hp;
 if(num&&!a.numMatch||total&&a.card.set?.cardCount?.official!=null&&!a.totalMatch||hp&&a.card.hp!=null&&!a.hpMatch)return null;
 const similar=sorted.slice(1).filter(b=>visualEvidence(b)>=0&&v-visualEvidence(b)<.055);
 // A same-looking sibling cannot be eliminated by name or HP alone. The collector
 // number/set denominator must distinguish it, or manual confirmation is required.
 if(similar.some(b=>!(num&&a.numMatch&&!b.numMatch)&&!(total&&a.totalMatch&&!b.totalMatch&&b.card.set?.cardCount?.official!=null)))return null;
 if(sorted[1]&&editionScore(a)-editionScore(sorted[1])<.85)return null;
 const old=automaticMatch(items,fields);if(old&&old.card.id===a.card.id)return a;
 const name=a.nameScore>=.88, strong=v>=.83&&a.visual>=.78;
 const independent=(num&&a.numMatch&&(name||a.hpMatch||a.totalMatch))||(name&&a.hpMatch&&!num);
 if(strong&&independent&&(!sorted[1]||v-visualEvidence(sorted[1])>=.06||num&&a.numMatch&&!sorted[1].numMatch||total&&a.totalMatch&&!sorted[1].totalMatch))return a;
 // Image-only lock is reserved for a nearly complete index, a large global
 // retrieval margin, strong full-image evidence and no plausible sibling.
 // It is disabled for partial/seed indexes and contradictory readable text.
 if(imageOnlyId===a.card.id&&!num&&!hp&&(!fields.name||name)&&a.visual>=.94&&a.deep>=.94&&(!sorted[1]||v-visualEvidence(sorted[1])>=.10))return a;
 return null;
}
// Check plausible omitted siblings, including missing images, rather than mistaking a
// truncated shortlist for an unambiguous exact edition. Compare collector numbers as strings.
export function omittedRivals(cards,items,fields){if(!items.length)return false;const a=items.slice().sort((x,y)=>editionScore(y)-editionScore(x))[0];const checked=new Set(items.filter(x=>visualEvidence(x)>=0||x.card.id===a.card.id).map(x=>x.card.id));return cards.some(c=>{if(checked.has(c.id)||norm(c.name)!==norm(a.card.name))return false;if(fields.number?.[0]&&numberNorm(c.localId)!==numberNorm(fields.number[0]))return false;if(fields.number?.[1]&&c.set?.cardCount?.official!=null&&numberNorm(c.set.cardCount.official)!==numberNorm(fields.number[1]))return false;if(fields.hp&&c.hp!=null&&Number(c.hp)!==Number(fields.hp))return false;return true;});}

export function imageOnlyCandidate(cards,hits,indexIds){const imageCards=cards.filter(c=>typeof c.image==='string'&&c.image.startsWith('https://assets.tcgdex.net/'));if(imageCards.length<1000||!(indexIds instanceof Set)||imageCards.filter(c=>indexIds.has(c.id)).length/imageCards.length<.98)return null;const top=hits.filter(h=>Number.isFinite(h.neural)).sort((a,b)=>b.neural-a.neural);return top.length>=2&&top[0].neural>=.94&&top[0].neural-top[1].neural>=.075?top[0].id:null;}

import {norm,numberNorm,parseNumber} from './core.js';
const exact=(a,b)=>norm(a)===norm(b)&&!!norm(a);
const official=c=>c.set?.cardCount?.official;
const same=(a,b)=>numberNorm(a)===numberNorm(b)&&!!numberNorm(a);
export function parseCollectorInput(value){const s=String(value??'').trim();return parseNumber(s)||(/^[A-Z]{0,4}\d{1,4}$/i.test(s)?[numberNorm(s)]:null);}
export function compatibleNumber(card,value){return Array.isArray(value)&&value.length>0&&same(card.localId,value[0])&&(!value[1]||official(card)==null||same(official(card),value[1]));}
// Numeric readings are evidence; card data remains authoritative. Never convert a guessed
// denominator into a fact merely because the same Pokémon name appears in the catalogue.
export function reconcileFields(fields,cards){
 const names=cards.filter(c=>exact(c.name,fields.name));if(!names.length)return fields;
 const evidence=(fields.raw?.numberEvidence||[]).filter(r=>r.ocrCount==null||r.ocrCount>0);const all=[...(fields.number?[{value:fields.number,score:6,count:2}]:[]),...evidence].filter(e=>e.value?.length);
 if(!all.length)return fields;
 const full=all.filter(e=>e.value.length===2&&e.score>=3),valid=full.filter(e=>names.some(c=>compatibleNumber(c,e.value)&&official(c)!=null));const pairs=new Map(valid.map(e=>[e.value.map(numberNorm).join('/'),e]));
 let number=null,reason='No matching complete collector number';
 if(pairs.size===1){number=[...pairs.values()][0].value;reason='Read pair matches the same-name catalogue';}
 else if(pairs.size>1){reason='Conflicting catalogue-compatible collector numbers';}
 else {
  // Repeated numerator with differing/missing denominators can still narrow candidates.
  const counts=new Map();for(const e of evidence){const n=numberNorm(e.value?.[0]);if(n)counts.set(n,(counts.get(n)||0)+(e.count||1));}
  const compatible=[...counts].filter(([n,count])=>count>=2&&names.some(c=>same(c.localId,n)));
  if(compatible.length===1){number=[compatible[0][0]];reason='Repeated collector numerator; denominator unverified';}
  // If catalogue set counts are absent, do not erase an independently agreed pair
  // just because verification metadata could not be fetched.
  if(!number&&fields.number?.length===2&&names.some(c=>same(c.localId,fields.number[0])&&official(c)==null)){number=fields.number;reason='Set count unavailable; retain raw pair';}
  if(!number&&fields.number?.length===1&&names.some(c=>same(c.localId,fields.number[0]))){number=fields.number;reason='Retain compatible promo/partial number';}
 }
 return {...fields,number,raw:{...fields.raw,originalNumber:fields.number,collectorResolution:reason}};
}
// When image evidence identifies an exact printing, obtain official HP/number from the
// full card record; only a unique catalogue-supported pair may bypass missing images.
export function exactCatalogueCard(items,fields,cards,{catalogueComplete=false}={}){
 if(!catalogueComplete||!fields.name||fields.number?.length!==2)return null;
 if(fields.raw?.nameCandidates?.length&&!fields.raw.nameCandidates.some(n=>exact(n.name,fields.name)&&n.score>=.98))return null;
 const raw=fields.raw?.numberEvidence;if(!Array.isArray(raw))return null;
 const strong=raw.some(r=>r.value?.length===2&&same(r.value[0],fields.number[0])&&same(r.value[1],fields.number[1])&&r.score>=6&&r.count>=2&&(r.ocrCount??r.count)>=2);
 if(!strong)return null;
 const matches=cards.filter(c=>exact(c.name,fields.name)&&compatibleNumber(c,fields.number));if(matches.length!==1)return null;
 const result=items.find(x=>x.card.id===matches[0].id);if(!result||!exact(result.card.name,fields.name)||!result.numMatch||!result.totalMatch||official(result.card)==null||fields.hp&&result.card.hp!=null&&Number(fields.hp)!==Number(result.card.hp))return null;
 // A grossly contradictory comparison indicates a potential wrong card; do not override it.
 if(Number.isFinite(result.visual)&&result.visual<.52)return null;
 if(items.some(x=>x.card.id!==result.card.id&&Number.isFinite(x.visual)&&x.visual>.86&&Number.isFinite(result.visual)&&x.visual-result.visual>.16))return null;
 return result;
}

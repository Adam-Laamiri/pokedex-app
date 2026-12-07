import {norm,numberNorm,rankWithDetails} from './core.js';
import {exactCatalogueCard} from './catalogue-fields.js';
import {omittedRivals} from './recognition-v9.js';
// Fast lane only for independently read full collector pairs, complete catalogue,
// unambiguous exact name/edition and no conflicting indexed visual evidence.
export function fastEditionCandidates(cards,ranked,fields,hits,{complete=false}={}){
 if(!complete||!fields.hp||!fields.name||fields.number?.length!==2)return [];
 if(fields.raw?.enhanced?.nameConflict||fields.raw?.enhanced?.hpConflict||fields.raw?.enhanced?.numberConflict)return [];
 if((fields.raw?.nameCandidates||[]).filter(n=>n.score>=.98).length>1)return [];
 const name=norm(fields.name),[n,d]=fields.number.map(numberNorm);
 const matches=cards.filter(c=>norm(c.name)===name&&numberNorm(c.localId)===n&&(!c.set?.cardCount?.official||numberNorm(c.set.cardCount.official)===d));
 if(matches.length!==1||!matches[0].set?.cardCount?.official)return [];
 const candidate=ranked.find(x=>x.card.id===matches[0].id);if(!candidate||candidate.nameScore<.98)return [];
 const provisional=rankWithDetails(candidate,fields);
 if(!exactCatalogueCard([provisional],fields,cards,{catalogueComplete:true}))return [];
 // Check any credible visual competitor plus other same-name rivals with unknown metadata.
 const strong=hits.filter(h=>h.id!==candidate.card.id&&h.score>=.78);
 if(strong.length>4)return [];
 const rivals=strong.map(h=>ranked.find(x=>x.card.id===h.id));if(rivals.some(x=>!x))return [];
 return [candidate,...rivals];
}
export function fastEditionResult(items,fields,cards){
 const a=exactCatalogueCard(items,fields,cards,{catalogueComplete:true});
 if(!a||!a.hpMatch||!Number.isFinite(a.visual)||a.visual<.90||!Number.isFinite(a.deep)||a.deep<.85)return null;
 if(omittedRivals(cards,items,fields))return null;
 if(items.some(b=>b.card.id!==a.card.id&&(!Number.isFinite(b.visual)||b.visual>=a.visual-.08)))return null;
 return a;
}

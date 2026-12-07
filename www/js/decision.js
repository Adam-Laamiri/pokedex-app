// Evidence gate: strong independent signals, explicit conflicts and ambiguity checks.
export function evidence(item,fields){const visual=Number.isFinite(item.visual)?item.visual:-1,deep=Number.isFinite(item.deep)?item.deep:-1;return {exactName:item.nameScore>=.98,name:item.nameScore>=.78,number:!!fields.number?.[0]&&!!item.numMatch,total:!!fields.number?.[1]&&!!item.totalMatch,hp:!!fields.hp&&!!item.hpMatch,visual,deep,score:item.score+Math.max(0,visual)*5+Math.max(0,deep)*4};}
export function automaticMatch(items,fields){if(!items.length)return null;const sorted=items.map(item=>({item,e:evidence(item,fields)})).sort((a,b)=>b.e.score-a.e.score);const {item,e}=sorted[0];if(fields.hp&&item.card.hp!=null&&!e.hp)return null;if(fields.number?.[0]&&!e.number)return null;if(fields.number?.[1]&&item.card.set?.cardCount?.official!=null&&!e.total)return null;
 const strongFull=e.exactName&&e.number&&e.total&&(!fields.hp||e.hp)&&e.visual>=.52&&(item.card.hp==null||!!fields.hp);
 const strongVisual=e.visual>=.83&&e.exactName&&((e.number&&e.total)||(e.number&&e.hp)||(e.total&&e.hp));
 const visualRescue=e.visual>=.88&&e.number&&e.total&&(!fields.hp||e.hp)&&(!sorted[1]||e.visual-sorted[1].e.visual>=.11);
 if(!strongFull&&!strongVisual&&!visualRescue)return null;
 const tied=sorted.slice(1).some(x=>x.e.exactName&&x.e.number&&x.e.total&&(!fields.hp||x.e.hp));if(tied)return null;
 if(sorted[1]&&e.score-sorted[1].e.score<1.6)return null;return item;}
export function closeQuad(a,b,w,h){return !!a&&!!b&&a.points.every((p,i)=>Math.hypot((p.x-b.points[i].x)/w,(p.y-b.points[i].y)/h)<.045);}

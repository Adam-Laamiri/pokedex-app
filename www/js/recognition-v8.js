import {norm, similarity} from './core.js';
// Search catalogue names, not OCR garbage. Keep short names exact; never force a weak match.
export function resolveNames(fields,cards){
 const inputs=[fields.name,...(fields.names||[])].filter(Boolean).map(s=>String(s).trim()).slice(0,12);
 const unique=[...new Set(cards.map(c=>c.name).filter(Boolean))];const scores=[];
 for(const name of unique){const n=norm(name);let score=0;for(const raw of inputs){const tokens=raw.split(/\s+/);for(let i=0;i<tokens.length;i++)for(let j=i+1;j<=Math.min(tokens.length,i+5);j++){const v=norm(tokens.slice(i,j).join(' '));if(v===n)score=Math.max(score,1);else if(n.length>=5&&v.length>=4)score=Math.max(score,similarity(v,n));}}if(score>=.72)scores.push({name,score});}
 scores.sort((a,b)=>b.score-a.score||b.name.length-a.name.length);const top=scores[0];const good=top&&top.score>=.8;const names=good?scores.filter(x=>x.score>=Math.max(.78,top.score-.09)).slice(0,8).map(x=>x.name):[];
 return {...fields,name:names[0]||'',names,raw:{...fields.raw,rawName:fields.name,nameCandidates:scores.slice(0,8)}};
}
export function captureReady(q,pixels){return q.mean>=28&&q.mean<=238&&q.glare<.42&&q.sharpness>=3.5&&q.detail>=12&&pixels>=300;}
export function chooseFrame(frames){return frames.filter(x=>captureReady(x.quality,x.pixels)).sort((a,b)=>b.quality.detail-a.quality.detail)[0]||null;}
export function narrationSpeed(value){const n=Number(value);return Number.isFinite(n)&&n>=.7&&n<=1.2?Math.round(n*20)/20:.85;}

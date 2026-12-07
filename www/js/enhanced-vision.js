import {numberNorm,parseNumber,norm} from './core.js';
export async function enhancedAvailable(){try{const r=await fetch('/.netlify/functions/recognize',{cache:'no-store',signal:AbortSignal.timeout(4000)});return r.ok&&(await r.json()).enabled===true;}catch{return false;}}
export function mergeEnhanced(fields,value){
 if(!value||typeof value!=='object')return fields;
 const name=typeof value.name==='string'?value.name.trim():'',hp=Number.isInteger(value.hp)&&value.hp>=10&&value.hp<=400&&value.hp%10===0?value.hp:null,rawNumber=typeof value.collectorNumber==='string'?value.collectorNumber.trim():'',number=parseNumber(rawNumber)||(/^[A-Z]{0,4}\d{1,4}$/i.test(rawNumber)?[numberNorm(rawNumber)]:null);
 // The model reads visible text; it never creates catalogue records or valuations.
 // Conflicting evidence stays uncertain rather than silently overriding local OCR.
 const same=(a,b)=>a?.join('/')===b?.join('/');
 const nameConflict=!!(fields.name&&name&&norm(fields.name)!==norm(name));
 const hpConflict=!!(fields.hp&&hp&&fields.hp!==hp),numberConflict=!!(fields.number&&number&&!same(fields.number,number));
 const evidence=[...(fields.raw?.numberEvidence||[])];if(number)evidence.push({value:number,score:3,count:1,ocrCount:1,source:'enhanced'});
 return {...fields,name:fields.name||name,names:[...new Set([...(fields.names||[]),fields.name,name].filter(Boolean))],hp:hpConflict?null:fields.hp||hp,number:numberConflict?null:fields.number||number,raw:{...fields.raw,numberEvidence:evidence,enhanced:{name,hp,number,setCode:value.setCode||null,nameConflict,hpConflict,numberConflict}}};
}
export async function readEnhanced(frame,fields,signal){try{const c=document.createElement('canvas'),s=Math.min(1,1056/Math.max(frame.width,frame.height));c.width=Math.round(frame.width*s);c.height=Math.round(frame.height*s);c.getContext('2d').drawImage(frame,0,0,c.width,c.height);const image=c.toDataURL('image/jpeg',.9);const controller=new AbortController(),abort=()=>controller.abort();if(signal?.aborted)return fields;signal?.addEventListener('abort',abort,{once:true});const timer=setTimeout(abort,24000);try{const r=await fetch('/.netlify/functions/recognize',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image,consent:true}),signal:controller.signal});if(!r.ok)return {...fields,raw:{...fields.raw,enhancedError:r.status}};return mergeEnhanced(fields,await r.json());}finally{clearTimeout(timer);signal?.removeEventListener('abort',abort);}}catch{return fields;}}

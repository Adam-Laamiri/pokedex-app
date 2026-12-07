import {readNumericFields,loadDigitModel} from './field-ocr.js';
import {locateFields} from './layout.js';
import {flip,fingerprint} from './geometry.js';
import {parseHeader,parseNumber,cosine} from './core.js';import {imageUrl,pool} from './api.js';
const scripts=new Map();function script(url){if(!scripts.has(url))scripts.set(url,new Promise((resolve,reject)=>{const s=document.createElement('script');s.src=url;s.async=true;const timer=setTimeout(()=>{s.remove();reject(Error('Library download timed out'));},30000);s.onload=()=>{clearTimeout(timer);resolve();};s.onerror=()=>{clearTimeout(timer);s.remove();reject(Error('Library unavailable'));};document.head.append(s);}).catch(e=>{scripts.delete(url);throw e;}));return scripts.get(url);}
let worker=null,workerPromise=null,workerLanguage='',workerGeneration=0,report=()=>{};
async function getWorker(language){if(workerLanguage!==language){await releaseOCR();workerLanguage=language;}if(!workerPromise){const generation=workerGeneration;workerPromise=(async()=>{await script('https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js');if(generation!==workerGeneration)throw Error('OCR cancelled');const w=await window.Tesseract.createWorker(language==='ja'?'jpn+eng':'eng',1,{logger:m=>{if(generation===workerGeneration)report(m);},errorHandler:()=>{}});if(generation!==workerGeneration){await w.terminate();throw Error('OCR cancelled');}worker=w;return w;})().catch(e=>{if(generation===workerGeneration)workerPromise=null;throw e;});}return workerPromise;}
export async function releaseOCR(){workerGeneration++;const w=worker;worker=null;workerPromise=null;workerLanguage='';report=()=>{};if(w)try{await w.terminate();}catch{}}
export function crop(source,x,y,w,h,outputW=756,outputH=1056){const c=document.createElement('canvas');c.width=outputW;c.height=outputH;c.getContext('2d',{willReadFrequently:true}).drawImage(source,x,y,w,h,0,0,outputW,outputH);return c;}
function region(source,x,y,w,h,contrast=1.4){const c=crop(source,x*source.width,y*source.height,w*source.width,h*source.height,Math.round(w*1500),Math.round(h*1500*source.height/source.width));const ctx=c.getContext('2d',{willReadFrequently:true});const im=ctx.getImageData(0,0,c.width,c.height);let sum=0;for(let i=0;i<im.data.length;i+=4){const g=.299*im.data[i]+.587*im.data[i+1]+.114*im.data[i+2];sum+=g;im.data[i]=im.data[i+1]=im.data[i+2]=g;}const mid=sum/(im.data.length/4);for(let i=0;i<im.data.length;i+=4){const v=Math.max(0,Math.min(255,(im.data[i]-mid)*contrast+128));im.data[i]=im.data[i+1]=im.data[i+2]=v;}ctx.putImageData(im,0,0);return c;}
function check(signal){if(signal?.aborted)throw new DOMException('Cancelled','AbortError');}
export async function readCard(source,signal,onProgress,language='en'){
 check(signal);const w=await getWorker(language);check(signal);const started=Date.now(),deadline=started+42000;
 report=m=>{if(!signal.aborted&&m.status==='recognizing text')onProgress('Reading card fields…',15+Math.round(m.progress*20));};
 const read=async(c,mode,whitelist='')=>{check(signal);await w.setParameters({tessedit_pageseg_mode:String(mode),tessedit_char_whitelist:whitelist,preserve_interword_spaces:'1',user_defined_dpi:'300'});const r=await w.recognize(c);check(signal);return r.data.text;};
 const header=await read(region(source,.12,.012,.69,.105,1.8),7);
 let parsed=parseHeader(header),header2='',hpText='',bottom='';
 // Keep the existing name reader; do not throw away partial fields on a numeric miss.
 if(!parsed.name||language==='en'){header2=await read(region(source,.025,.02,.95,.095,1.9),7);const second=parseHeader(header2);parsed={name:parsed.name||second.name,names:[...new Set([...parsed.names,...second.names])],hp:parsed.hp||second.hp};}
 onProgress('Reading HP and collector number…',24);
 const numeric=await readNumericFields(source,read,{header:header+'\n'+header2,signal,deadline,model:await loadDigitModel()});
 return {...parsed,hp:numeric.hp,number:numeric.number,raw:{header,header2,hpText,bottom,numericPasses:numeric.passes,hpEvidence:numeric.hpEvidence,numberEvidence:numeric.numberEvidence}};
}
function canvasOf(img,w=32,h=44){return crop(img,0,0,img.naturalWidth||img.videoWidth||img.width,img.naturalHeight||img.videoHeight||img.height,w,h);}
// Aligned visual descriptor: per-channel low-frequency colour and local luminance gradients.
export function descriptor(source){const c=canvasOf(source),d=c.getContext('2d',{willReadFrequently:true}).getImageData(0,0,32,44).data;const out=[],g=[];let mean=0;for(let i=0;i<d.length;i+=4){const l=(.299*d[i]+.587*d[i+1]+.114*d[i+2])/255;g.push(l);mean+=l;}mean/=g.length;for(let i=0;i<g.length;i++){out.push((g[i]-mean)*1.5,(d[i*4]-d[i*4+1])/255,(d[i*4+2]-d[i*4+1])/255);if(i%32<31)out.push((g[i+1]-g[i])*2);if(i<32*43)out.push((g[i+32]-g[i])*2);}return out;}
let modelPromise=null;async function neuralModel(){if(!modelPromise)modelPromise=(async()=>{await script('https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.min.js');await script('https://cdn.jsdelivr.net/npm/@tensorflow-models/mobilenet@2.1.1/dist/mobilenet.min.js');await window.tf.ready();return await Promise.race([window.mobilenet.load({version:2,alpha:1.0}),new Promise((_,reject)=>setTimeout(()=>reject(Error('Vision model download timed out')),30000))]);})().catch(e=>{modelPromise=null;throw e;});return modelPromise;}
async function embedding(model,img){const t=model.infer(img,true);try{return Array.from(await t.data());}finally{t.dispose();}}
export async function neuralEmbedding(img){const model=await neuralModel();return embedding(model,canvasOf(img,756,1056));}
function loadImage(url,signal){return new Promise((resolve,reject)=>{if(!url||signal?.aborted){reject(Error('No image'));return;}const i=new Image();i.crossOrigin='anonymous';const timer=setTimeout(()=>finish(null),6500);function finish(result){clearTimeout(timer);signal?.removeEventListener('abort',abort);i.onload=i.onerror=null;if(result)resolve(result);else reject(Error('Reference image unavailable'));}const abort=()=>finish(null);signal?.addEventListener('abort',abort,{once:true});i.onload=()=>finish(i);i.onerror=()=>finish(null);i.src=url;});}
export function regionDescriptor(img,rect){const [x,y,w,h]=rect;const iw=img.naturalWidth||img.width,ih=img.naturalHeight||img.height;const c=crop(img,x*iw,y*ih,w*iw,h*ih,120,160);return {fine:descriptor(c),coarse:fingerprint(c)};}
const zones=[[.04,.04,.92,.92],[.06,.08,.88,.57],[.04,.64,.92,.32]];
export function alignmentQuery(img){return zones.map(r=>[-.035,0,.035].flatMap(dx=>[-.035,0,.035].map(dy=>regionDescriptor(img,[Math.max(0,r[0]+dx),Math.max(0,r[1]+dy),r[2],r[3]]))));}
export function alignedSimilarity(query,img){const values=zones.map((r,i)=>{const d=regionDescriptor(img,r);return Math.max(...query[i].map(q=>.30*(cosine(q.fine,d.fine)??-1)+.70*(cosine(q.coarse,d.coarse)??-1)));});return .55*values[0]+.30*values[1]+.15*values[2];}
// Bounded in-memory reference feature cache. Never cache failed downloads or
// cancelled inferences. A URL identifies the actual reference image/quality.
const referenceFeatures=new Map(), queryFeatures=new WeakMap();
const MAX_REFERENCE_CACHE=96;
function touchReference(key,value){referenceFeatures.delete(key);referenceFeatures.set(key,value);while(referenceFeatures.size>MAX_REFERENCE_CACHE)referenceFeatures.delete(referenceFeatures.keys().next().value);}
function prepareQuery(source){let q=queryFeatures.get(source);if(!q){const reverse=flip(source);q={reverse,full:descriptor(source),reverseFull:descriptor(reverse),aligned:alignmentQuery(source),reverseAligned:alignmentQuery(reverse),embeddings:null};queryFeatures.set(source,q);}return q;}
function preparedSimilarity(query,regions){const values=regions.map((d,i)=>Math.max(...query[i].map(q=>.30*(cosine(q.fine,d.fine)??-1)+.70*(cosine(q.coarse,d.coarse)??-1))));return .55*values[0]+.30*values[1]+.15*values[2];}
// Start the model while the user is still positioning a card, rather than after OCR.
export function warmNeuralModel(){return neuralModel().catch(()=>null);}
export async function visualRank(source,items,{neural=true,signal,onProgress=()=>{}}={}){
 check(signal);const q=prepareQuery(source);let model=null;
 if(neural){onProgress('Loading neural vision model…',55);try{model=await neuralModel();check(signal);if(!q.embeddings)q.embeddings=[await embedding(model,source),await embedding(model,q.reverse)];}catch{model=null;}}
 check(signal);let completed=0,cacheHits=0;
 // More network concurrency; no reduction in candidate count or similarity precision.
 const result=await pool(items,6,async item=>{check(signal);let visual=null,deep=null,flipped=false;try{
  const url=imageUrl(item.card);if(!url)throw Error('Missing reference');let ref=referenceFeatures.get(url);
  if(ref&&(!model||ref.deep)){cacheHits++;touchReference(url,ref);}else{
   const img=await loadImage(url,signal);check(signal);const scaled=canvasOf(img,756,1056);
   if(!ref)ref={full:descriptor(scaled),regions:zones.map(r=>regionDescriptor(scaled,r)),deep:null};
   if(model&&q.embeddings&&!ref.deep){try{ref.deep=await embedding(model,scaled);}catch{}}
   check(signal);touchReference(url,ref);
  }
  const a=Math.max(cosine(q.full,ref.full)??-1,preparedSimilarity(q.aligned,ref.regions)),b=Math.max(cosine(q.reverseFull,ref.full)??-1,preparedSimilarity(q.reverseAligned,ref.regions));flipped=b>a;visual=Math.max(a,b);
  if(model&&q.embeddings&&ref.deep)deep=cosine(q.embeddings[flipped?1:0],ref.deep);
 }catch{}completed++;if(!signal?.aborted)onProgress(`Comparing reference images ${completed}/${items.length}…`,55+Math.round(completed/items.length*33));return {...item,visual,deep,flipped};});
 check(signal);return {items:result.filter(Boolean),neuralUsed:!!model&&result.some(x=>x?.deep!=null),visualUsed:result.some(x=>x?.visual!=null),cacheHits};
}
export function quality(source){const c=canvasOf(source,128,176),a=c.getContext('2d',{willReadFrequently:true}).getImageData(0,0,128,176).data;let n=0,mean=0,glare=0,edges=0;const g=[];for(let i=0;i<a.length;i+=4){const v=(a[i]+a[i+1]+a[i+2])/3;g.push(v);mean+=v;n++;if(v>249)glare++;}for(let i=129;i<g.length-129;i++){if(i%128===0||i%128===127)continue;edges+=Math.abs(4*g[i]-g[i-1]-g[i+1]-g[i-128]-g[i+128]);}const fine=canvasOf(source,384,536),f=fine.getContext('2d',{willReadFrequently:true}).getImageData(0,0,384,536).data;const l=new Float32Array(384*536);for(let i=0;i<l.length;i++)l[i]=.299*f[4*i]+.587*f[4*i+1]+.114*f[4*i+2];let variance=0,count=0;for(let y=5;y<531;y+=2)for(let x=5;x<379;x+=2){if(y>80&&y<420)continue;const i=y*384+x,v=4*l[i]-l[i-1]-l[i+1]-l[i-384]-l[i+384];variance+=v*v;count++;}return {mean:mean/n,glare:glare/n,sharpness:edges/n,detail:Math.sqrt(variance/count)};}

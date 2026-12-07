import {createHash,randomUUID} from 'node:crypto';import {enabled,user} from './_account.mjs';
import {auth,response,supabase} from './_shared.mjs';
const profiles=['classic','rotom','kalos'],languages=['en','sv'];
const intLimit=(v,d,max)=>Math.max(1,Math.min(max,Math.floor(Number(v)||d)));
// Native origins are set by the owner at build/deploy time, never by users.
function requestOrigin(event){return event.headers?.origin||event.headers?.Origin||'';}
function cors(event){const origin=requestOrigin(event);const allowed=(process.env.VOICE_NATIVE_ORIGINS||'').split(',').map(s=>s.trim()).filter(Boolean);return allowed.includes(origin)?{'Access-Control-Allow-Origin':origin,'Vary':'Origin','Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type'}:{};}
function originOK(event){const origin=requestOrigin(event);if(!origin)return true;if(Object.keys(cors(event)).length)return true;try{const u=new URL(origin),host=event.headers?.host||event.headers?.Host;return u.protocol==='https:'&&u.host===host;}catch{return false;}}
function json(event,statusCode,value){const r=response(statusCode,value);return {...r,headers:{...r.headers,...cors(event)}};}
export async function handler(event){
 if(event.httpMethod==='OPTIONS')return Object.keys(cors(event)).length?{statusCode:204,headers:cors(event),body:''}:json(event,403,{error:'Origin not permitted'});
 if(event.httpMethod!=='POST')return json(event,405,{error:'POST only'});
 // The owner explicitly activates anonymous beta playback; all callers share a hard DB budget.
 // Origin checking is not authentication. Keep this disabled until quotas and abuse controls are deployed.
 if(!enabled()&&process.env.VOICE_PUBLIC_BETA!=='true'&&!auth(event))return json(event,401,{error:'Voice unavailable'});
 if(!originOK(event))return json(event,403,{error:'Origin not permitted'});
 if(!event.body||event.body.length>5000)return json(event,413,{error:'Too large'});
 let text,language,profile;try{({text,language,profile}=JSON.parse(event.body));}catch{return json(event,400,{error:'Invalid JSON'});}
 if(typeof text!=='string'||!text.trim()||text.length>900)return json(event,400,{error:'Invalid narration'});
 if(!profiles.includes(profile)||!languages.includes(language))return json(event,400,{error:'Invalid voice profile or language'});
 const key=process.env.ELEVENLABS_API_KEY,id=process.env['LICENSED_VOICE_ID_'+profile.toUpperCase()+'_'+language.toUpperCase()];
 if(!key||!id)return json(event,503,{error:'Voice unavailable'});
 let lease=null,cacheKey=null;try{
  if(enabled()){
   const u=await user(event);if(!u)return json(event,401,{error:'Sign in to use voices'});
   cacheKey=createHash('sha256').update(JSON.stringify(['v8',id,profile,language,text])).digest('hex');lease=randomUUID();
   const state=await supabase('rpc/carddex_voice_begin',{p_user:u.id,p_key:cacheKey,p_chars:text.length,p_daily:intLimit(process.env.TTS_DAILY_LIMIT,10,10000),p_monthly:intLimit(process.env.TTS_MONTHLY_CHAR_LIMIT,30000,2000000),p_lease:lease});
   if(state?.state==='cached'){lease=null;return {statusCode:200,headers:{'Content-Type':'audio/mpeg','Cache-Control':'no-store',...cors(event)},isBase64Encoded:true,body:state.audio};}
   if(state?.state!=='generate'){lease=null;return json(event,state?.state==='busy'?409:429,{error:state?.state==='user_limit'?'Account voice allowance reached':state?.state==='busy'?'Voice is being generated. Retry shortly.':'Voice usage limit reached'});}
  }else{
  const reserved=await supabase('rpc/reserve_voice_budget',{p_chars:text.length,p_daily:intLimit(process.env.TTS_DAILY_LIMIT,10,100),p_monthly:intLimit(process.env.TTS_MONTHLY_CHAR_LIMIT,30000,250000)});
  if(reserved!==true)return json(event,429,{error:'Voice usage limit reached'});}
  const style={classic:{stability:.72,style:.08},rotom:{stability:.38,style:.36},kalos:{stability:.60,style:.18}}[profile];
  const r=await fetch('https://api.elevenlabs.io/v1/text-to-speech/'+encodeURIComponent(id)+'?output_format=mp3_44100_128',{method:'POST',headers:{'xi-api-key':key,'Content-Type':'application/json',Accept:'audio/mpeg'},body:JSON.stringify({text,model_id:'eleven_multilingual_v2',language_code:language,voice_settings:{...style,similarity_boost:.7,use_speaker_boost:true}}),signal:AbortSignal.timeout(15000)});
  if(!r.ok||!r.headers.get('content-type')?.startsWith('audio/'))return json(event,502,{error:'Voice provider unavailable'});
  const bytes=Buffer.from(await r.arrayBuffer());if(!bytes.length||bytes.length>4_000_000)return json(event,502,{error:'Invalid audio'});
  if(lease){await supabase('rpc/carddex_voice_finish',{p_key:cacheKey,p_lease:lease,p_audio:bytes.toString('base64')});lease=null;}
  return {statusCode:200,headers:{'Content-Type':'audio/mpeg','Cache-Control':'no-store',...cors(event)},isBase64Encoded:true,body:bytes.toString('base64')};
 }catch{return json(event,503,{error:'Voice service unavailable'});}finally{if(lease)await supabase('rpc/carddex_voice_finish',{p_key:cacheKey,p_lease:lease,p_audio:null}).catch(()=>{});}
}

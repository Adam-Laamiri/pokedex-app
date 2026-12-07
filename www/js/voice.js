import {NATIVE_VOICE_API} from './voice-config.js';
export const voiceProfiles=Object.freeze([{id:'classic',label:'Classic Pokédex style',description:'Measured, calm, clear electronic narrator.'},{id:'rotom',label:'Rotom style',description:'Upbeat, expressive and lightly electronic.'},{id:'kalos',label:'Kalos Pokédex style',description:'Friendly, clear feminine narrator.'}]);
export const previewText=language=>language==='sv'?'Hej! Jag är redo att identifiera ditt nästa Pokémonkort.':'Hey! I’m ready to identify your next Pokémon card.';
export const voiceApi=(native=false,configured=NATIVE_VOICE_API)=>{
 if(!native)return '/api/tts';
 try{const u=new URL(configured);return u.protocol==='https:'&&u.pathname==='/api/tts'&&!u.username&&!u.password&&!u.search&&!u.hash?u.href:null;}catch{return null;}
};
const CACHE_NAME='carddex-voice-audio-v7';const MAX_CACHE=40;const cache=new Map();let audio=null,url=null,run=0,controller=null,source=null,ctx=null;
const unavailable='Voice is temporarily unavailable. Please try again later.';
export function stopVoice(){run++;controller?.abort();controller=null;if(source){source.onended=null;try{source.stop();}catch{}source.disconnect();source=null;}if(audio){audio.onended=null;audio.onerror=null;audio.pause();audio=null;}if(url){URL.revokeObjectURL(url);url=null;}}
async function diskKey(key){try{if(!globalThis.caches||!globalThis.crypto?.subtle||!['https:','http:'].includes(location.protocol))return null;const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(key)));return new URL('/__carddex_audio_cache__/'+Array.from(hash,n=>n.toString(16).padStart(2,'0')).join(''),location.origin).href;}catch{return null;}}
async function readDisk(key){try{const id=await diskKey(key);if(!id)return null;const c=await caches.open(CACHE_NAME);const r=await c.match(id);return r?.headers.get('Content-Type')?.startsWith('audio/')?await r.blob():null;}catch{return null;}}
async function writeDisk(key,blob){try{const id=await diskKey(key);if(!id)return;const c=await caches.open(CACHE_NAME);await c.put(id,new Response(blob,{headers:{'Content-Type':blob.type}}));const keys=await c.keys();for(const k of keys.slice(0,Math.max(0,keys.length-MAX_CACHE)))await c.delete(k);}catch{/* storage can be disabled or full */}}
export async function playVoice(text,settings,notify){stopVoice();const token=run;if(!text?.trim())return;const alive=()=>token===run;const profile=voiceProfiles.some(p=>p.id===settings.voice)?settings.voice:'rotom';const language=settings.language==='sv'?'sv':'en';const native=globalThis.Capacitor?.isNativePlatform?.()===true||location.protocol==='capacitor:';const endpoint=voiceApi(native);if(!endpoint){notify(unavailable,false);return;}text=text.trim().slice(0,900);const key=[endpoint,profile,language,text].join('\n');
 try{let blob=cache.get(key)||await readDisk(key);if(!alive())return;
 if(!blob){controller=new AbortController();const local=controller,timer=setTimeout(()=>local.abort(),180000);notify('Generating voice…',false);
 try{const r=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text,language,profile}),signal:local.signal,credentials:'same-origin'});if(!r.ok)throw Error(r.status===429?'Voice usage limit reached. Please try again later.':unavailable);if(!r.headers.get('content-type')?.startsWith('audio/'))throw Error(unavailable);blob=await r.blob();if(!blob.size||blob.size>16_000_000)throw Error(unavailable);if(!alive())return;void writeDisk(key,blob);}finally{clearTimeout(timer);}}
 if(!alive())return;cache.set(key,blob);if(cache.size>25)cache.delete(cache.keys().next().value);
 const complete=()=>{if(alive()){stopVoice();notify('Voice complete',false);}};
 // A user gesture unlocks the AudioContext before asynchronous synthesis begins.
 // This avoids relying only on HTML audio autoplay after a camera scan on mobile.
 if(ctx?.state==='running'&&typeof ctx.decodeAudioData==='function'){
  let decoded;try{decoded=await ctx.decodeAudioData(await blob.arrayBuffer());}catch{/* try HTML audio for formats not supported by this AudioContext */}
  if(!alive())return;if(decoded&&ctx.state==='running'){source=ctx.createBufferSource();source.buffer=decoded;source.connect(ctx.destination);source.onended=complete;source.start();notify('Voice playing',true);return;}
 }
 url=URL.createObjectURL(blob);audio=new Audio(url);audio.onended=complete;audio.onerror=()=>{if(alive()){stopVoice();notify('Audio failed. Try again.',false);}};await audio.play();if(alive())notify('Voice playing',true);
 }catch(e){if(alive()){stopVoice();const message=e?.name==='NotAllowedError'?'Playback blocked. Tap Play entry.':e?.name==='AbortError'?'Voice generation timed out.':e?.message==='Voice usage limit reached. Please try again later.'?e.message:unavailable;notify(message,false);}}}
export function unlockAudio(){try{const C=window.AudioContext||window.webkitAudioContext;if(C){ctx??=new C();ctx.resume().catch(()=>{});}}catch{}}
export function beep(){try{if(!ctx||ctx.state!=='running')return;const t=ctx.currentTime;for(const [f,d,a] of [[523.25,0,.045],[783.99,.09,.032]]){const g=ctx.createGain(),o=ctx.createOscillator();o.type='sine';g.gain.setValueAtTime(.001,t+d);g.gain.exponentialRampToValueAtTime(a,t+d+.025);g.gain.exponentialRampToValueAtTime(.001,t+d+.36);o.frequency.value=f;o.connect(g).connect(ctx.destination);o.start(t+d);o.stop(t+d+.37);}}catch{}}

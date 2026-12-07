let account={enabled:false,user:null,usage:null,billing:false};let refreshPromise;
const api='/api/account';
async function request(action,extra={}){const r=await fetch(api,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,...extra})});const j=await r.json();if(!r.ok)throw Error(j.error||'Account unavailable');return j;}
export async function accountStatus(){try{const r=await fetch(api,{cache:'no-store',credentials:'same-origin'});if(!r.ok)return account;let next=await r.json();if(next.enabled&&!next.user){if(!refreshPromise)refreshPromise=request('refresh').catch(()=>null).finally(()=>{refreshPromise=null;});const refreshed=await refreshPromise;if(refreshed?.ok){const r2=await fetch(api,{cache:'no-store',credentials:'same-origin'});if(r2.ok)next=await r2.json();}}account=next;return account;}catch{return account;}}
export const accountInfo=()=>account;
export const signIn=(email,password,signup=false)=>request(signup?'signup':'login',{email,password});
export const signOut=()=>request('logout');
export async function billing(action){const r=await fetch('/api/billing',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify({action})});const data=await r.json();if(!r.ok)throw Error(data.error||'Billing unavailable');const url=new URL(data.url);if(url.protocol!=='https:'||!['checkout.stripe.com','billing.stripe.com'].includes(url.hostname))throw Error('Invalid billing URL');location.assign(url.href);}

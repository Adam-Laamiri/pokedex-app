// Waveform-similarity overlap/add: stretch duration without resampling the pitch.
// Output duration changes; every copied audio segment retains its original sample spacing.
export function stretchChannels(channels,sampleRate,rate){
 if(rate===1||!channels.length||channels[0].length<sampleRate*.12)return channels;
 const n=channels[0].length,outN=Math.round(n/rate),hop=Math.round(sampleRate*.025),search=Math.round(sampleRate*.012),step=Math.max(2,Math.round(sampleRate/8000)),probe=Math.max(4,Math.round(sampleRate/4000));
 const outs=channels.map(()=>new Float32Array(outN));let previous=0;
 for(let k=0,pos=0;pos<outN;pos+=hop,k++){
  const expected=Math.min(Math.max(0,n-hop*2),Math.round(pos*rate));let best=expected;
  if(k){let top=-Infinity;const lo=Math.max(0,previous+1,expected-search),hi=Math.min(Math.max(0,n-hop*2),expected+search);for(let x=lo;x<=hi;x+=step){let ab=0,aa=0,bb=0;for(let i=0;i<hop&&pos+i<outN;i+=probe){const a=outs[0][pos+i],b=channels[0][x+i]||0;ab+=a*b;aa+=a*a;bb+=b*b;}const corr=ab/Math.sqrt(aa*bb+1e-12)-Math.abs(x-expected)/(search||1)*.025;if(corr>top){top=corr;best=x;}}}
  for(let c=0;c<channels.length;c++){const a=channels[c],o=outs[c];for(let i=0;i<hop*2&&pos+i<outN;i++){const value=a[best+i]||0;if(k&&i<hop){const w=i/hop;o[pos+i]=o[pos+i]*(1-w)+value*w;}else o[pos+i]=value;}}
  previous=best;
 }
 // Short fade to avoid discontinuities at the trimmed end.
 const fade=Math.min(outN,Math.round(sampleRate*.008));for(const o of outs)for(let i=0;i<fade;i++)o[outN-1-i]*=i/fade;
 return outs;
}
export function stretchBuffer(ctx,buffer,rate){if(rate===1)return buffer;const channels=Array.from({length:buffer.numberOfChannels},(_,i)=>buffer.getChannelData(i));const data=stretchChannels(channels,buffer.sampleRate,rate);if(data===channels)return buffer;const out=ctx.createBuffer(data.length,data[0].length,buffer.sampleRate);data.forEach((v,i)=>out.copyToChannel(v,i));return out;}

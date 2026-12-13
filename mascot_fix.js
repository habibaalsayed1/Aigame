(()=>{
'use strict';
const videos='video.mascot-video,video#mobileMascot';
const states=new Map();
const style=document.createElement('style');
style.textContent=`.mascot-cutout{position:relative;display:inline-block;vertical-align:middle;max-width:100%;line-height:0;flex-shrink:0}.mascot-cutout>video{display:block;opacity:.015!important}.mascot-cutout>canvas{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;pointer-events:none;background:transparent!important;border:0!important;filter:none!important}.mascot-cutout:not(.ready)>video{opacity:1!important}`;
document.head.append(style);
function active(v){return !document.hidden&&v.getClientRects().length>0&&(!v.closest('#stage')||!!v.closest('section.on'));}
function start(v){if(!active(v))return;v.muted=true;v.defaultMuted=true;v.playsInline=true;v.loop=true;v.autoplay=true;if(v.paused||v.ended)v.play().catch(()=>{});}
function attach(v){if(states.has(v))return;const wrap=document.createElement('span'),c=document.createElement('canvas');wrap.className='mascot-cutout';c.setAttribute('aria-hidden','true');v.before(wrap);wrap.append(v,c);const ctx=c.getContext('2d',{willReadFrequently:true,alpha:true});if(!ctx){wrap.before(v);wrap.remove();return;}
const st={v,c,ctx,wrap,last:-1,lastMotion:performance.now(),lastTry:0,src:'',bg:null};states.set(v,st);
for(const name of ['loadeddata','canplay','playing','loadedmetadata','seeked'])v.addEventListener(name,()=>{start(v);draw(st);});v.addEventListener('emptied',()=>{st.last=-1;st.bg=null;wrap.classList.remove('ready');});v.addEventListener('ended',()=>{v.currentTime=0;start(v)});start(v);}
function quant(a){return a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];}
function draw(s){const {v,c,ctx,wrap}=s;if(v.readyState<2||!v.videoWidth||!active(v))return;if(s.src!==v.currentSrc){s.src=v.currentSrc;s.last=-1;s.bg=null;}
if(s.last===v.currentTime)return;s.last=v.currentTime;s.lastMotion=performance.now();const f=Math.min(1,384/Math.max(v.videoWidth,v.videoHeight)),w=Math.max(2,Math.round(v.videoWidth*f)),h=Math.max(2,Math.round(v.videoHeight*f));if(c.width!==w||c.height!==h){c.width=w;c.height=h;}
try{ctx.drawImage(v,0,0,w,h);const im=ctx.getImageData(0,0,w,h),d=im.data;const edge=[];const add=(x,y)=>{const p=(y*w+x)*4;edge.push([d[p],d[p+1],d[p+2]])};for(let x=0;x<w;x+=Math.max(1,Math.floor(w/32))){add(x,0);add(x,h-1);}for(let y=0;y<h;y+=Math.max(1,Math.floor(h/32))){add(0,y);add(w-1,y);}
const bg=[0,1,2].map(k=>quant(edge.map(e=>e[k])));const dist=(r,g,b)=>{const dr=r-bg[0],dg=g-bg[1],db=b-bg[2];return Math.sqrt(.42*(dr*dr+dg*dg+db*db)+.58*((dr-dg)**2+(db-dg)**2));};const ed=edge.map(e=>dist(...e));const noise=quant(ed);const low=Math.max(10,Math.min(32,noise*2.2+8)),high=low+Math.max(22,Math.min(44,noise*1.6+20));
// Remove connected background and feather its edge; do not erase matching colors inside the mascot.
const n=w*h,seen=new Uint8Array(n),queue=new Int32Array(n);let tail=0,head=0;function push(i){if(seen[i])return;const p=i*4;if(dist(d[p],d[p+1],d[p+2])>high)return;seen[i]=1;queue[tail++]=i;}
for(let x=0;x<w;x++){push(x);push((h-1)*w+x);}for(let y=0;y<h;y++){push(y*w);push(y*w+w-1);}while(head<tail){const i=queue[head++],x=i%w,y=(i/w)|0;if(x)push(i-1);if(x+1<w)push(i+1);if(y)push(i-w);if(y+1<h)push(i+w);}
for(let j=0;j<tail;j++){const p=queue[j]*4,t=dist(d[p],d[p+1],d[p+2]);let a=Math.max(0,Math.min(1,(t-low)/(high-low)));a=a*a*(3-2*a);d[p+3]=Math.round(255*a);if(a>.10&&a<.99)for(let k=0;k<3;k++)d[p+k]=Math.max(0,Math.min(255,(d[p+k]-(1-a)*bg[k])/a));}
ctx.putImageData(im,0,0);wrap.classList.add('ready');}catch(err){wrap.classList.remove('ready');}
}
function scan(){document.querySelectorAll(videos).forEach(attach);for(const [v,s] of states)if(!v.isConnected)states.delete(v);}
let lastScan=0;function tick(t){if(t-lastScan>350){scan();for(const [v,s] of states){if(!active(v)){if(!v.paused)v.pause();continue;}if(v.paused||v.ended||t-s.lastMotion>1200){if(t-s.lastTry>1000){s.lastTry=t;start(v);if(!v.paused&&v.readyState>=2&&t-s.lastMotion>2500&&Number.isFinite(v.duration)&&v.duration>0){try{v.currentTime=(v.currentTime+.10)%v.duration;}catch(e){}}}}}lastScan=t;}
for(const [v,s] of states)draw(s);requestAnimationFrame(tick);}
new MutationObserver(scan).observe(document.body,{childList:true,subtree:true});document.addEventListener('visibilitychange',()=>{for(const v of states.keys())start(v)});for(const event of ['pointerdown','touchend','keydown'])document.addEventListener(event,()=>{for(const v of states.keys())start(v)},{passive:true});scan();requestAnimationFrame(tick);
})();

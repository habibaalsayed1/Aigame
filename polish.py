"""Visual upgrade layer. Original deck, game questions and score logic remain unchanged."""
import base64, json, re, io, threading, functools, math
from pathlib import Path
from PIL import Image, ImageSequence
ROOT = Path(__file__).resolve().parent
KEYS = ('hello', *(f'q{i}' for i in range(8)), 'winner')
LOCK = threading.Lock()

CSS = r'''
.plushscene .botbubble{display:none!important}
.plushscene{gap:0}
.plushscene .plush,.plushscene .pose-pop{animation:softDrift 3.6s ease-in-out infinite!important;transform-origin:50% 75%;will-change:transform}
.among-round .plushscene .plush{width:325px;height:280px}
.among-intro .plushscene .plush{width:350px;height:290px}
#res .plushscene .plush{width:320px;height:280px}
#mobileMascot{animation:softDrift 3.6s ease-in-out infinite;transform-origin:50% 75%}
@keyframes softDrift{0%,100%{transform:translateY(0) scale(1)}50%{transform:translateY(-5px) scale(1.012,.995)}}
#stage>section.on{animation-duration:.76s;animation-timing-function:cubic-bezier(.22,.8,.25,1)}
#stage>section.on[data-t=z]{animation-name:cinemaZoom}
#stage>section.on[data-t=l]{animation-name:cinemaSlide}
#stage>section.on[data-t=u]{animation-name:cinemaRise}
#stage>section.on[data-t=f]{animation-name:cinemaFlip}
#stage>section.on[data-t=c]{animation-name:cinemaReveal}
@keyframes cinemaZoom{from{opacity:0;transform:scale(.94)}to{opacity:1;transform:none}}
@keyframes cinemaSlide{from{opacity:0;transform:translateX(120px)}to{opacity:1;transform:none}}
@keyframes cinemaRise{from{opacity:0;transform:translateY(85px)}to{opacity:1;transform:none}}
@keyframes cinemaFlip{from{opacity:0;transform:perspective(1800px) rotateY(-18deg) scale(.97)}to{opacity:1;transform:none}}
@keyframes cinemaReveal{from{opacity:0;clip-path:inset(0 100% 0 0 round 20px)}to{opacity:1;clip-path:inset(0)}}
#stage .r{transition:opacity .48s ease,transform .72s cubic-bezier(.2,.85,.25,1);transform:translateY(38px) scale(.96)}
#stage .r.l{transform:translateX(-80px)}
#stage .r.z{transform:scale(.75)}
#stage .r.on{transform:none}
#stage .metricgrid article,#stage .stats3 .tile{position:relative;overflow:hidden}
#stage .metricgrid article{padding-bottom:30px}
#stage .metricgrid article[data-metric]::after{content:"";position:absolute;bottom:0;left:0;width:0;height:11px;background:linear-gradient(90deg,var(--rb),var(--tl));border-radius:0 9px 9px 0;transition:width 1.45s cubic-bezier(.15,.85,.25,1)}
#stage .metricgrid article[data-metric].on::after{width:var(--metric)}
#stage .metricgrid strong,#stage .bigline,#stage .val,#stage .big,#stage .studyhead b{font-variant-numeric:tabular-nums}
#stage .num-run{display:inline-block;font-variant-numeric:tabular-nums}
#stage .metricgrid article.on strong,#stage .stats3 .tile.on .bigline,#stage .r.on .big,#stage .studyhead.on b{animation:metricBloom .8s cubic-bezier(.2,.8,.2,1) both}
@keyframes metricBloom{from{transform:scale(.82);opacity:.25}to{transform:scale(1);opacity:1}}
#stage .bar i{transition:width 1.55s cubic-bezier(.12,.85,.2,1)}
#stage .flowwide article,#stage .implementation-flow article{position:relative;overflow:visible}
#stage .flowwide article:not(:first-child)::before,#stage .implementation-flow article:not(:first-child)::before{content:"➜";position:absolute;left:-27px;top:43%;z-index:8;color:var(--rb);font-size:32px;font-weight:800;opacity:0;transform:translateX(-10px)}
#stage .flowwide article.on:not(:first-child)::before,#stage .implementation-flow article.on:not(:first-child)::before{animation:arrowIn .65s .13s ease-out forwards}
@keyframes arrowIn{to{opacity:1;transform:none}}
#stage .flowwide article.on .ic,#stage .implementation-flow article.on .ic{animation:iconIn .8s cubic-bezier(.2,.8,.2,1) both}
@keyframes iconIn{from{transform:translateY(12px) scale(.75) rotate(-7deg);opacity:.1}to{transform:none;opacity:1}}
#stage .implementation-flow .stepnum{color:var(--rb);font-size:33px}
#stage .implementation-flow article.on .stepnum{animation:metricBloom .7s both}
#stage .among-round.on .opt{animation:optionIn .46s ease-out both}
#stage .among-round.on .opt:nth-child(2){animation-delay:.06s}
#stage .among-round.on .opt:nth-child(3){animation-delay:.12s}
#stage .among-round.on .opt:nth-child(4){animation-delay:.18s}
@keyframes optionIn{from{opacity:0;transform:translateX(25px)}to{opacity:1;transform:none}}
#stage .feedback-panel.visible{animation:cinemaRise .45s ease-out}
#stage #res.on .podium article{animation:cinemaRise .65s ease-out both}
#stage #res.on .podium article:nth-child(2){animation-delay:.1s}
#stage #res.on .podium article:nth-child(3){animation-delay:.2s}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
'''
JS = r'''
(()=> {
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 const stage=document.querySelector('#stage'); if(!stage)return;
 const selected=stage.querySelectorAll('.metricgrid strong,.bigline,.val,.studyhead b,section:not([data-g]) .big,.shortcards h3');
 selected.forEach(el=>{
   if(el.childElementCount||!/^\s*[+−-]?\d/.test(el.textContent))return;
   if(el.closest('.shortcards')&&!/(vs|%|×|\/)/.test(el.textContent))return;
   const text=el.textContent, parts=text.split(/([+−-]?\d+(?:\.\d+)?)/g), frag=document.createDocumentFragment();
   parts.forEach((p,i)=>{
     if(i%2===0){frag.append(document.createTextNode(p));return}
     const span=document.createElement('span');span.className='num-run';span.dataset.final=p;span.textContent=p;frag.append(span);
   });
   el.replaceChildren(frag);
   if(el.matches('.metricgrid strong')){
     const m=text.match(/(\d+(?:\.\d+)?)%/);
     if(m){const card=el.closest('article');card.dataset.metric='';card.style.setProperty('--metric',m[1]+'%')}
   }
 });
 const played=new WeakMap();
 function animateNumber(el){
   const orig=el.dataset.final;if(!orig)return;
   const token={};played.set(el,token);
   if(reduced){el.textContent=orig;return}
   const sign=/^[+−-]/.test(orig)?orig[0]:'';
   const abs=Number(sign?orig.slice(1):orig), decimals=(orig.split('.')[1]||'').length, start=performance.now();
   function tick(now){
     if(played.get(el)!==token)return;
     const p=Math.min(1,(now-start)/1250);
     el.textContent=p===1?orig:sign+(abs*(1-Math.pow(1-p,3))).toFixed(decimals);
     if(p<1)requestAnimationFrame(tick);
   }
   requestAnimationFrame(tick);
 }
 function sync(){
   stage.querySelectorAll('.num-run').forEach(el=>{
     const section=el.closest('section'),reveal=el.closest('[data-s]');
     const visible=section&&section.classList.contains('on')&&(!reveal||reveal.classList.contains('on'));
     if(visible&&!el.dataset.active){el.dataset.active='1';animateNumber(el)}
     if(!visible&&el.dataset.active){delete el.dataset.active;played.delete(el);el.textContent=el.dataset.final}
   });
 }
 new MutationObserver(sync).observe(stage,{subtree:true,attributes:true,attributeFilter:['class']});sync();
 const modes=['z','l','u','c','f','u','l','z','c','u','f','l','z'];
 [...stage.querySelectorAll('section:not([data-g])')].forEach((s,i)=>{if(!s.classList.contains('on'))s.dataset.t=modes[i%modes.length]});
 // Preload all mascot animations ahead of the game without blocking the first slide.
 function preload(){ for(const k of ['hello','q0','q1','q2','q3','q4','q5','q6','q7','winner']){const img=new Image();img.src='/motion/'+k+'.webp';} }
 if('requestIdleCallback' in window)requestIdleCallback(preload,{timeout:3000});else setTimeout(preload,1200);
})();
'''

@functools.lru_cache(maxsize=1)
def sources():
    raw=(ROOT/'index.html').read_text(encoding='utf-8')
    match=re.search(r'const POSES=(\{[^\n]+\});',raw)
    if not match: raise ValueError('Existing mascot assets not found in index.html')
    poses=json.loads(match.group(1))
    return {k:base64.b64decode(poses[k].split(',',1)[1]) for k in KEYS}

@functools.lru_cache(maxsize=2)
def page(name):
    html=(ROOT/name).read_text(encoding='utf-8')
    html=re.sub(r'("(?:hello|q[0-7]|winner)")\s*:\s*"data:image/gif;base64,[^"]+"',
                lambda m:m.group(1)+':"/motion/'+m.group(1)[1:-1]+'.webp"',html)
    if name=='join.html':
        html=re.sub(r'(<img id="mobileMascot"[^>]*src=")data:image/gif;base64,[^"]+"',r'\g<1>/motion/hello.webp"',html)
    html=html.replace('</style>','</style><style>'+CSS+'</style>',1)
    if name=='index.html': html=html.replace('</body>','<script>'+JS+'</script></body>',1)
    return html.encode('utf-8')

@functools.lru_cache(maxsize=10)
def _motion(key):
    original=sources()[key]
    try:
        import cv2
        import numpy as np
        cv2.setNumThreads(1)
        with Image.open(io.BytesIO(original)) as gif:
            frames,timing=[],[]
            for f in ImageSequence.Iterator(gif):
                frames.append(np.asarray(f.convert('RGB')).copy())
                timing.append(max(40,int(f.info.get('duration',100))))
        if len(frames)<2:return original,'image/gif'
        h,w=frames[0].shape[:2]
        yy,xx=np.mgrid[:h,:w].astype(np.float32)
        out,durations=[],[]
        for i,a in enumerate(frames):
            b=frames[(i+1)%len(frames)]
            ga,gb=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY),cv2.cvtColor(b,cv2.COLOR_RGB2GRAY)
            fwd=cv2.calcOpticalFlowFarneback(ga,gb,None,.5,3,19,3,5,1.2,0)
            rev=cv2.calcOpticalFlowFarneback(gb,ga,None,.5,3,19,3,5,1.2,0)
            n=max(1,min(32,math.ceil(timing[i]/40)))
            for k in range(n):
                t=k/n
                if not k: frame=a
                else:
                    wa=cv2.remap(a,xx-t*fwd[:,:,0],yy-t*fwd[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
                    wb=cv2.remap(b,xx-(1-t)*rev[:,:,0],yy-(1-t)*rev[:,:,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
                    frame=cv2.addWeighted(wa,1-t,wb,t,0)
                out.append(Image.fromarray(frame))
                durations.append(round(timing[i]*(k+1)/n)-round(timing[i]*k/n))
        buf=io.BytesIO()
        out[0].save(buf,format='WEBP',save_all=True,append_images=out[1:],duration=durations,loop=0,quality=80,method=3)
        return buf.getvalue(),'image/webp'
    except Exception as err:
        print('Motion fallback:',key,str(err),flush=True)
        return original,'image/gif'

def motion(key):
    if key not in KEYS:return None
    with LOCK:return _motion(key)

def warm():
    for key in KEYS:
        try:motion(key)
        except Exception as err:print('Motion warmup:',key,str(err),flush=True)

from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import json,time,secrets,threading,os,io,qrcode,re
import polish
ROOT=Path(__file__).resolve().parent

# Presenter-only research revisions. The game, media routes, and player page are unchanged.
RESEARCH_CSS = r'''
#stage .mode-examples{gap:24px;justify-content:center}
#stage .mode-examples h2,#stage .experiment-visual h2{font-size:66px}
.mode-example-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;align-items:stretch}
.mode-example{--accent:var(--rb);background:#fff;border-top:10px solid var(--accent);border-radius:22px;padding:25px 24px;box-shadow:0 6px 0 #e7e0cf;display:flex;flex-direction:column;gap:16px;min-width:0}
.mode-example:nth-child(2){--accent:var(--tl)}.mode-example:nth-child(3){--accent:var(--pu)}
.mode-example h3{font-size:35px;line-height:1.1;color:var(--accent);margin:0}
.mode-example .mode-sub{font-size:24px;font-weight:600;color:var(--mu);line-height:1.2;min-height:58px}
.mode-window{box-sizing:border-box;background:#f1f3f8;border:2px solid #dce2ef;border-radius:15px;padding:18px;height:310px;display:flex;flex-direction:column;gap:13px;justify-content:center}
.mode-window.code-window{background:#172437;color:#fff;border-color:#172437;justify-content:flex-start}
.mode-window .file-name{font-size:20px;color:#b7c6de;font-weight:700;text-align:right}
.mode-window pre{font:500 23px/1.5 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre;margin:0;letter-spacing:-.045em}
.mode-window .ghost{color:#a0aec4}.mode-window .tab-key{align-self:flex-start;border:1px solid #a0aec4;border-radius:7px;padding:6px 10px;font-size:18px;color:#e1e8f5}
.mode-window .chat-user{background:#e3eafa;border-radius:14px;padding:13px 15px;margin-left:30px;font-size:24px;line-height:1.25;font-weight:700}
.mode-window .chat-ai{background:#fff;border-radius:14px;padding:14px 15px;font-size:23px;line-height:1.3}
.mode-window .chat-ai b{display:block;color:var(--tl);font-size:18px;margin-bottom:4px}
.mode-window.form-window{gap:6px;padding:12px 16px}
.form-window .field-label{font-size:18px;color:var(--mu);font-weight:700}
.form-window .field-value{background:white;border:1px solid #dce2ef;border-radius:8px;font-size:21px;line-height:1.18;padding:7px 10px;font-weight:600}
.mode-example .mode-fit,.mode-example .mode-risk{font-size:25px;line-height:1.3}
.mode-fit{margin-top:auto}.mode-fit b{color:#087e78}.mode-risk b{color:var(--tc)}
#stage .experiment-visual{gap:19px;justify-content:center}
.experiment-visual .research-labels>div{padding:12px 20px}
.exp-root{background:#f3e6b9;border-radius:18px;padding:12px 25px;text-align:center;font-size:30px;font-weight:700}
.exp-root b{font-size:57px;color:var(--nv);line-height:1}
.exp-root small{display:block;font-size:23px;font-weight:600;color:var(--mu)}
.exp-fork{height:30px;width:50%;margin:-10px auto -12px;border-top:4px solid #9ca6b9;border-left:4px solid #9ca6b9;border-right:4px solid #9ca6b9;position:relative}
.exp-fork::before{content:"";position:absolute;left:50%;top:-15px;height:15px;border-left:4px solid #9ca6b9}
.exp-groups{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.exp-groups article{border-radius:18px;padding:18px 24px;display:grid;grid-template-columns:125px 1fr;align-items:center;gap:20px;background:#e8edf5;color:var(--nv);border-left:10px solid #64748b}
.exp-groups article:nth-child(2){background:#dcf1ed;border-color:var(--tl)}
.exp-groups .exp-count{font-size:76px;font-weight:800;line-height:1;color:#52627a}.exp-groups article:nth-child(2) .exp-count{color:#087e78}
.exp-groups h3{font-size:34px;margin:0 0 5px}.exp-groups p{font-size:25px;line-height:1.25}
.exp-tasks{background:white;border-radius:16px;padding:14px 23px;text-align:center;font-size:30px;font-weight:800;box-shadow:0 4px 0 #e7e0cf}
.exp-tasks small{display:block;font-size:24px;color:var(--mu);font-weight:600;margin-top:4px}
.exp-measures{background:#e0eee9;border-left:10px solid var(--tl);border-radius:14px;padding:14px 22px;font-size:27px;line-height:1.3}
.exp-measures b{display:block;color:#087e78;font-size:29px;margin-bottom:4px}
.exp-foot{font-size:23px;color:var(--mu);font-weight:600;line-height:1.25;text-align:center}
#stage .mode-example.r.on .mode-window{animation:modeWindowIn .5s .15s both}
@keyframes modeWindowIn{from{opacity:.3;transform:translateY(12px)}to{opacity:1;transform:none}}
@media(prefers-reduced-motion:reduce){#stage .mode-example.r.on .mode-window{animation:none}}
'''
MODE_SLIDE = r'''
<section class="mode-examples" data-ch="Academic research · Interaction modes" data-t="u" data-n="Habiba · Introduce the three modes before the research questions. Examples are illustrative, not screenshots of the experimental interfaces.">
<div class="chapter">Academic research · Interaction modes</div>
<h2 class="r" data-s="0">Three AI <span class="hl">interaction modes</span></h2>
<div class="mode-example-grid">
<article class="mode-example r" data-s="1"><h3>01 · Inline assistance</h3><p class="mode-sub">Autocomplete inside the code editor</p><div class="mode-window code-window"><div class="file-name">main.py</div><pre>def calculate_total(prices):
    total = 0
<span class="ghost">    for price in prices:
        total += price
    return total</span></pre><span class="tab-key">Tab to accept</span></div><p class="mode-fit"><b>Best for:</b> Simple and repetitive tasks.</p><p class="mode-risk"><b>Risk:</b> Accepting suggestions without understanding them.</p></article>
<article class="mode-example r" data-s="2"><h3>02 · Chat assistance</h3><p class="mode-sub">Conversational interaction</p><div class="mode-window"><div class="chat-user">Why does my authentication function fail?</div><div class="chat-ai"><b>AI ASSISTANT</b>Your function does not check whether the token has expired. Let’s examine the validation logic.</div></div><p class="mode-fit"><b>Best for:</b> Complex tasks and debugging.</p><p class="mode-risk"><b>Risk:</b> Long conversations and misleading explanations.</p></article>
<article class="mode-example r" data-s="3"><h3>03 · Structured assistance</h3><p class="mode-sub">Guided, form-like prompting</p><div class="mode-window form-window"><span class="field-label">Task goal</span><div class="field-value">Validate user login</div><span class="field-label">Requirements</span><div class="field-value">Check credentials and token expiry</div><span class="field-label">Constraints</span><div class="field-value">Handle invalid inputs securely</div><span class="field-label">Expected tests</span><div class="field-value">Valid, invalid and expired tokens</div></div><p class="mode-fit"><b>Best for:</b> Novices, especially on medium-complexity tasks.</p><p class="mode-risk"><b>Risk:</b> Additional effort for experienced developers.</p></article>
</div><div class="r keyline" data-s="4">Same AI backend. Different ways to interact, think and verify.</div>
</section>
'''
EXPERIMENT_BODY = r'''
<div class="chapter">Academic research · Method</div>
<h2 class="r" data-s="0">How the researchers <span class="hl">tested AI</span></h2>
<div class="research-labels"><div class="r" data-s="1"><b>Research type · purpose</b><strong>Explanatory + exploratory</strong></div><div class="r" data-s="1"><b>Methodology · approach</b><strong>Mixed methods</strong> · experiment + interviews</div></div>
<div class="r exp-root" data-s="2"><b>60</b> developers<small>Randomized assignment · balanced by experience and AI familiarity</small></div>
<div class="r exp-fork" data-s="3"></div>
<div class="exp-groups"><article class="r" data-s="3"><span class="exp-count">24</span><div><h3>Control group</h3><p>Without AI · same three tasks in balanced order</p></div></article><article class="r" data-s="4"><span class="exp-count">36</span><div><h3>AI group</h3><p>Each developer used all three modes: Inline, Chat and Structured.</p></div></article></div>
<div class="r exp-tasks" data-s="5">3 Python tasks per developer · 180 task observations<small>CSV/JSON parsing · authentication debugging · batch REST requests</small></div>
<div class="r exp-measures" data-s="6"><b>Measured outcomes</b>Time · Correctness · Workload · Stress · Fatigue · Verification load</div>
<div class="r exp-foot" data-s="7">Randomized controlled experiment · same GPT-4o backend and tests · mixed-effects analysis · 60 qualitative interviews</div>
'''
def refine_research(html):
    rq=re.search(r'<section class="rqslide"[\s\S]*?</section>',html)
    method=re.search(r'<section class="compactstudy method-detail"[\s\S]*?</section>',html)
    if rq is not None and method is not None and rq.end()<=method.start():
        original_method=method.group(0)
        boundary=original_method.find('"><div class="chapter">')
        if boundary>=0:
            opening=original_method[:boundary+2].replace('class="compactstudy method-detail"','class="experiment-visual"',1)
            html=html[:rq.start()]+MODE_SLIDE+opening+EXPERIMENT_BODY+'</section>'+rq.group(0)+html[rq.end():method.start()]+html[method.end():]
    second=re.search(r'<section class="compact rq2-detail"[\s\S]*?</section>',html)
    third=re.search(r'<section class="rq3-detail"[\s\S]*?</section>',html)
    if second and third and third.end()<=second.start():
        html=html[:third.start()]+second.group(0)+html[third.end():second.start()]+third.group(0)+html[second.end():]
    html=html.replace('<button aria-label="Notes" id="nb">N</button>','',1)
    html=html.replace("document.getElementById('nb').onclick=()=>nt.style.display=nt.style.display==='block'?'none':'block';",'',1)
    html=html.replace("if(e.key.toLowerCase()==='n')document.getElementById('nb').click()",'',1)
    return html.replace('</style>','</style><style>'+RESEARCH_CSS+'</style>',1)

# Apply the existing cutout renderer to both the presenter and player pages.
from functools import lru_cache
@lru_cache(maxsize=2)
def page(name):
    html=polish.page(name).decode('utf-8')
    if name=='index.html':html=refine_research(html)
    js=(ROOT/'mascot_fix.js').read_text(encoding='utf-8')
    return html.replace('</body>', '<script>'+js+'</script></body>',1).encode('utf-8')
Q=json.loads((ROOT/'questions.json').read_text()); rooms={}; lock=threading.RLock(); duration=10000
now=lambda:int(time.time()*1000)
def state(r,pid=None,host=False):
 j=r['round']; left=max(0,r['end']-now()) if j>=0 else 0; phase='lobby' if j<0 else 'question' if left else 'reveal'; votes=r['votes'].get(j,{})
 leaders=[]
 for p,name in r['players'].items():
  good=[v[p] for k,v in r['votes'].items() if (k!=j or phase=='reveal') and p in v and v[p][0]==Q[k]['correct']]
  leaders.append({'id':p,'name':name,'score':len(good),'speed':sum(x[1] for x in good)})
 leaders.sort(key=lambda x:(-x['score'],x['speed'],x['name'].casefold()))
 out=dict(round=j,remaining=left,phase=phase,count=len(r['players']),submitted=len(votes))
 if j>=0:
  q=Q[j];out['question']={k:q[k] for k in ['title','prompt','code','choices']}
  if phase=='reveal':out.update(correct=q['correct'],why=q['why'],tally=[sum(v[0]==k for v in votes.values()) for k in range(len(q['choices']))])
 if host:out['leaders']=[{'name':x['name'],'score':x['score']} for x in leaders]
 if pid:
  n=next((i for i,x in enumerate(leaders) if x['id']==pid),None);out.update(myScore=leaders[n]['score'] if n is not None else 0,rank=n+1 if n is not None else None,myAnswer=votes.get(pid,[None])[0])
 return out
class H(BaseHTTPRequestHandler):
 def send(self,x,status=200,typ='application/json',cache='no-store'):
  if isinstance(x,dict):x=json.dumps(x,ensure_ascii=False).encode()
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(x)));self.send_header('Cache-Control',cache);self.end_headers();self.wfile.write(x)
 def do_HEAD(self):
  p=urlparse(self.path).path
  if p.startswith('/media/') and p.endswith('.mp4'):return self.serve_media(p[len('/media/'):-4],head=True)
  self.send_response(404);self.end_headers()
 def serve_media(self,key,head=False):
  p=polish.media_path(key)
  if p is None:self.send_response(404);self.end_headers();return
  size=p.stat().st_size;start=0;end=size-1;status=200
  r=self.headers.get('Range')
  if r:
   try:
    unit,span=r.split('=',1);lo,hi=span.split('-',1)
    if unit!='bytes' or ',' in span or not (lo or hi):raise ValueError()
    if lo:start=int(lo);end=min(int(hi),size-1) if hi else size-1
    else:start=max(0,size-int(hi))
    if start<0 or start>end or start>=size:raise ValueError()
    status=206
   except ValueError:
    self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return
  self.send_response(status);self.send_header('Content-Type','video/mp4');self.send_header('Accept-Ranges','bytes');self.send_header('Content-Length',str(end-start+1));self.send_header('Cache-Control','no-cache')
  if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
  self.end_headers()
  if not head:
   try:
    with p.open('rb') as f:
     f.seek(start);remaining=end-start+1
     while remaining:
      chunk=f.read(min(65536,remaining))
      if not chunk:break
      self.wfile.write(chunk);remaining-=len(chunk)
   except (BrokenPipeError,ConnectionResetError):pass
 def do_GET(self):
  p=urlparse(self.path);a={k:v[0] for k,v in parse_qs(p.query).items()}
  if p.path in ('/','/join'):return self.send(page('index.html' if p.path=='/' else 'join.html'),typ='text/html; charset=utf-8')
  if p.path.startswith('/media/') and p.path.endswith('.mp4'):
   return self.serve_media(p.path[len('/media/'):-4])
  with lock:
   r=rooms.get(a.get('code','').upper())
   if not r:return self.send({'error':'Room not found'},404)
   if p.path=='/qr':
    f=io.BytesIO();qrcode.make(r['join']).save(f,format='PNG');return self.send(f.getvalue(),typ='image/png')
   if p.path=='/api/state':
    host=secrets.compare_digest(str(a.get('host','')),r['host']);pid=a.get('player')
    if not host and pid not in r['players']:return self.send({'error':'Join first'},403)
    return self.send(state(r,pid,host))
  return self.send({'error':'Not found'},404)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length',0))
   if n>8192:return self.send({'error':'Too large'},413)
   a=json.loads(self.rfile.read(n) or b'{}')
   with lock:
    if self.path=='/api/room':
     for k in list(rooms):
      if now()-rooms[k]['created']>21600000:del rooms[k]
     if len(rooms)>=200:return self.send({'error':'Room limit'},429)
     code=secrets.token_hex(3).upper()
     while code in rooms:code=secrets.token_hex(3).upper()
     host=secrets.token_urlsafe(24);origin=os.getenv('PUBLIC_URL') or (self.headers.get('X-Forwarded-Proto','http')+'://'+self.headers.get('Host','localhost:8000'));join=origin.rstrip('/')+'/join?code='+code
     rooms[code]=dict(host=host,join=join,round=-1,end=0,players={},votes={},created=now());return self.send(dict(code=code,host=host,join=join,qr='/qr?code='+code))
    r=rooms.get(str(a.get('code','')).upper())
    if not r:return self.send({'error':'Room not found'},404)
    if self.path=='/api/join':
     name=' '.join(str(a.get('name','')).split())[:24]
     if not name:return self.send({'error':'Enter nickname'},400)
     if r['round']>=0:return self.send({'error':'Game already started'},409)
     if len(r['players'])>=200:return self.send({'error':'Room full'},409)
     if name.casefold() in [x.casefold() for x in r['players'].values()]:return self.send({'error':'Nickname taken'},409)
     pid=secrets.token_urlsafe(20);r['players'][pid]=name;return self.send({'player':pid})
    if self.path=='/api/start':
     if not secrets.compare_digest(str(a.get('host','')),r['host']):return self.send({'error':'Host only'},403)
     j=a.get('round')
     if type(j)!=int or not 0<=j<len(Q):return self.send({'error':'Invalid round'},400)
     if j==r['round']:return self.send(state(r,host=True))
     if j!=r['round']+1 or now()<r['end']:return self.send({'error':'Advance in order'},409)
     r['round']=j;r['end']=now()+duration;r['votes'][j]={};return self.send(state(r,host=True))
    if self.path=='/api/vote':
     pid=a.get('player');j=a.get('round');k=a.get('choice')
     if pid not in r['players']:return self.send({'error':'Join first'},403)
     if type(j)!=int or not 0<=j<len(Q) or j!=r['round'] or type(k)!=int or not 0<=k<len(Q[j]['choices']) or now()>=r['end']:return self.send({'error':'Voting closed'},409)
     if pid in r['votes'][j]:return self.send({'error':'Already voted'},409)
     r['votes'][j][pid]=(k,max(0,duration-(r['end']-now())));return self.send({'ok':True})
   return self.send({'error':'Not found'},404)
  except (ValueError,TypeError,KeyError):return self.send({'error':'Invalid request'},400)
if __name__=='__main__':
 ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT',8000))),H).serve_forever()

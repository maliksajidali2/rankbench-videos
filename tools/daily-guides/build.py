# Turn a scenes JSON plus one narration WAV per scene into a HyperFrames
# composition (film/index.html), a voice track and subtitles.
# Usage: python build.py STEM.json [portrait]
import json,sys,wave,html,re,os
from pathlib import Path
import numpy as np

LEAD=0.35   # silence before each line
TAIL=0.75   # breathing room after each line
OUTRO=7.0
CHAPTERS=['The problem','Diagnosis','The fix','Check it worked']
V2=os.getenv('RB_STYLE')=='v2'   # new motion style (cold open, write-on, chapter transitions, spotlight, tip, sound effects), same as Tech4U
if V2:import style2 as S2
V3=os.getenv('RB_STYLE')=='v3'   # mixed styles: a different picture, movement and sound for each scene (style3.py)
if V3:import style3 as S3
AV=os.getenv('RB_AVATAR','') if V3 else ''   # on-screen presenter: cartoon or human (presenter.py)
if AV:import presenter as PR

def esc(t):return html.escape(str(t),quote=True)

def wav_len(p):
 with wave.open(str(p)) as f:return f.getnframes()/f.getframerate()

def words_timed(line,start,dur):
 """Approximate word timings from word length and punctuation pauses."""
 ws=line.split();wt=[]
 for w in ws:
  x=len(re.sub(r'\W','',w))+1.6
  if w[-1] in ',;:':x+=2.5
  if w[-1] in '.!?':x+=3.5
  wt.append(x)
 tot=sum(wt);t=start;out=[]
 for w,x in zip(ws,wt):
  d=dur*x/tot;out.append((w,t,d));t+=d
 return out

def chunks(words,n=7):
 """Group words into caption lines that break at punctuation where possible."""
 out=[];cur=[]
 for w in words:
  cur.append(w)
  if len(cur)>=n or (len(cur)>=3 and w[0][-1] in ',.;:!?'):out.append(cur);cur=[]
 if cur:
  if out and len(cur)<3:out[-1]+=cur
  else:out.append(cur)
 return out

# ---------- scene visuals ----------
def v_hook(s):return f'<div class="hook-big">{S2.write_on(s.get("big") or s["title"])}</div>' if V2 else f'<div class="hook-big a">{esc(s.get("big") or s["title"])}</div>'
def v_point(s):return f'<div class="card point"><div class="q a">“</div><div class="pt">{S2.write_on(s.get("phrase") or s["title"])}</div></div>' if V2 else f'<div class="card point"><div class="q a">“</div><div class="pt a">{esc(s.get("phrase") or s["title"])}</div></div>'
RING='<svg class="ring" viewBox="0 0 100 100" preserveAspectRatio="none"><ellipse cx="50" cy="50" rx="48" ry="45" pathLength="1"/></svg>'
def v_stat(s):return f'<div class="card stat"><div class="num pop"{" style=font-size:"+str(int(900/len(str(s.get("value","!")))))+"px" if len(str(s.get("value","!")))>4 else ""}>{esc(s.get("value","!"))}</div><div class="lbl a">{esc(s.get("label",""))}</div></div>'
def v_list(s):
 done=s.get('done')
 li=''.join(f'<div class="li a"><span class="tick pop {"ok" if done else ""}">{"✓" if done else i+1}</span><span>{esc(x)}</span></div>' for i,x in enumerate(s.get('items',[])[:4]))
 return f'<div class="card list">{li}</div>'
def v_steps(s):
 it=s.get('items',[])[:4]
 li=''.join(f'<div class="step a"><div class="sn">{i+1}</div><div class="st">{esc(x)}</div></div>'+('<div class="arrow a">→</div>' if i<len(it)-1 else '') for i,x in enumerate(it))
 return f'<div class="steps">{li}</div>'
def v_compare(s):
 bad=s.get('bad','right')
 def side(k):
  if bad=='none':return f'<div class="side neutral a"><div class="sl">{esc(s.get(k+"_label",""))}</div><div class="sv">{esc(s.get(k,""))}</div></div>'   # two options, neither is wrong
  b='bad' if k==bad else 'good';sp=' spot' if V2 and b=='good' and bad in ('left','right') else ''
  return f'<div class="side {b}{sp} a">{RING if sp else ""}<div class="sl">{esc(s.get(k+"_label",""))}</div><div class="sv">{esc(s.get(k,""))}</div><div class="mark pop">{"✕" if b=="bad" else "✓"}</div></div>'
 return f'<div class="compare">{side("left")}<div class="vs a">vs</div>{side("right")}</div>'
def v_split(s):
 sides=''.join(f'<div class="side neutral a"><div class="sv">{esc(s.get(k,""))}</div><div class="half"><span class="fill grow"></span></div></div>' for k in ('left','right'))
 return f'<div class="compare">{sides}</div><div class="split-lbl a">{esc(s.get("label",""))}</div>'
def v_search(s):
 rs=''.join(f'<div class="res a {"flag-"+r.get("flag","").lower() if r.get("flag") else ""}"><div class="pin">●</div><div><div class="rt">{esc(r.get("title",""))}</div><div class="rm">{esc(r.get("meta",""))}</div></div>'+(f'<div class="chip pop c-{esc(r["flag"].lower())}">{esc(r["flag"])}</div>' if r.get("flag") else '')+'</div>' for r in s.get('results',[])[:3])
 return f'<div class="card search"><div class="bar a"><span class="mag">⌕</span><span class="typed">{esc(s.get("query",""))}</span></div>{rs}</div>'
def v_map(s):
 fixed=s.get('fixed')
 grid=''.join(f'<div class="road h" style="top:{y}%"></div>' for y in (22,48,74))+''.join(f'<div class="road v" style="left:{x}%"></div>' for x in (18,46,78))
 return (f'<div class="card map"><div class="mapbg">{grid}<div class="blk" style="left:50%;top:27%">Shop</div>'
  f'<div class="spot wrong" style="left:{"80%" if not fixed else "55%"};top:{"78%" if not fixed else "52%"}"><span>{esc(s.get("wrong",""))}</span></div>'
  f'<div class="spot right" style="left:60%;top:22%"><span>{esc(s.get("right",""))}</span></div>'
  f'<div class="mpin {"moves" if fixed else "drops"}" style="left:{"80%" if not fixed else "55%"};top:{"78%" if not fixed else "52%"}"></div></div></div>')
def v_table(s):
 cols=s.get('cols',[])[:3];rows=s.get('rows',[])[:4]
 # highlight cells that disagree with the first row
 def cell(r,j):
  bad=len(rows)>1 and r[j]!=rows[0][j] and j>0
  return f'<td class="{"bad" if bad else ""}">{esc(r[j] if j<len(r) else "")}</td>'
 body=''.join('<tr class="a">'+''.join(cell(r,j) for j in range(len(cols)))+'</tr>' for r in rows)
 return f'<div class="card"><table><tr class="a">{"".join(f"<th>{esc(c)}</th>" for c in cols)}</tr>{body}</table></div>'
def v_bars(s):
 vals=[float(v) for v in s.get('values',[])][:6];labs=s.get('labels',[])[:6];m=max(vals or [1])
 best=max(vals) if vals else None
 bars=''.join(f'<div class="bcol{" spot" if V2 and v==best else ""}">{RING if V2 and v==best else ""}<div class="b grow" style="height:{max(4,v/m*100):.0f}%"></div><div class="bl">{esc(labs[i] if i<len(labs) else "")}</div></div>' for i,v in enumerate(vals))
 return f'<div class="card bars"><div class="bt a">{esc(s.get("label",""))}</div><div class="bw">{bars}</div></div>'
def v_quote(s):return f'<div class="card quote"><div class="stars a">★★☆☆☆</div><div class="qt a">“{esc(s.get("text",""))}”</div><div class="who a">{esc(s.get("who",""))}</div></div>'
def v_timeline(s):
 it=s.get('items',[])[:4]
 li=''.join(f'<div class="tp a"><div class="dot pop"></div><div class="tt">{esc(x)}</div></div>' for x in it)
 return f'<div class="tl"><div class="tline grow-x"></div>{li}</div>'
def _pairs(v):
 # same as plan.pairs: accept {"Name":"value"}, [{"label":..,"value":..}], [["Name","value"]] or ["Name"]
 if isinstance(v,dict):v=list(v.items())
 out=[]
 for x in v or []:
  if isinstance(x,dict):vals=list(x.values());out.append((x.get('field',x.get('name',x.get('label',vals[0] if vals else ''))),x.get('value',vals[1] if len(vals)>1 else '')))
  elif isinstance(x,(list,tuple)):out.append(tuple((list(x)+['',''])[:2]))
  else:out.append((x,''))
 return out
def v_form(s):
 f=''.join(f'<div class="fld a"><div class="fl">{esc(a)}</div><div class="fv"><span>{esc(b)}</span><span class="caret"></span></div></div>' for a,b in _pairs(s.get('fields'))[:3])
 return f'<div class="card form">{f}<div class="save pop">Save changes</div></div>'
KINDS={k[2:]:v for k,v in globals().items() if k.startswith('v_')}

def build(src,portrait=False,pick=None,out=None):
 src=Path(src);d=json.loads(src.read_text());idx=pick or list(range(len(d['scenes'])));sc=[d['scenes'][j] for j in idx]
 tag=out or src.stem
 W,H=(1080,1920) if portrait else (1920,1080)
 film=Path(__file__).parent/'film'
 # timings
 def chap_of(i):return sc[i].get('chapter') or ((d.get('chapters') or CHAPTERS)[min(3,idx[i]*4//len(d['scenes']))] if i else '')
 CH=d.get('chapters') or CHAPTERS
 t=S2.COLD if V2 else 0.0;timing=[];gaps=[]
 for i,s in enumerate(sc):
  if V3 and not portrait and i and chap_of(i)!=chap_of(i-1) and chap_of(i) in CH and i>1:gaps.append((t,chap_of(i-1),chap_of(i)));t+=S3.GAP
  if V2 and not portrait and i>=2 and chap_of(i)!=chap_of(i-1) and chap_of(i-1) in CH and chap_of(i) in CH:gaps.append((t,chap_of(i-1),chap_of(i)));t+=S2.CHAPTER
  L=wav_len(src.with_name(f'{src.stem}.{idx[i]:02}.wav'))
  dur=LEAD+L+TAIL+(0.6 if i==0 else 0)
  if V2 and i==0:dur=max(2.2,dur-S2.COLD)   # the hook is spoken over the cold open, so the voice starts at once
  timing.append((t,dur,L));t+=dur
 end=src.with_name(f'{src.stem}.{len(d["scenes"]):02}.wav')   # v3: the outro line, narrated as one extra scene
 end=end if V3 and d.get('outro_line') and end.exists() else None
 total=t+(max(OUTRO,.6+wav_len(end)+1.4) if end else OUTRO)
 said=[LEAD if V2 and i==0 else st+LEAD for i,(st,_,_) in enumerate(timing)]
 # voice track at 48 kHz mono
 sr=24000;voice=np.zeros(int(total*sr)+sr,np.float32)
 for i,(st,dur,L) in enumerate(timing):
  with wave.open(str(src.with_name(f'{src.stem}.{idx[i]:02}.wav'))) as f:a=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(np.float32)/32767
  o=int(said[i]*sr);voice[o:o+len(a)]+=a
 if end:
  with wave.open(str(end)) as f:a=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype(np.float32)/32767
  o=int((t+.6)*sr);voice[o:o+len(a)]+=a
 with wave.open(str(src.with_name(tag+'.voice.wav')),'wb') as f:
  f.setparams((1,2,sr,0,'NONE','NONE'));f.writeframes((np.clip(voice,-1,1)*32767).astype('<i2').tobytes())
 # html
 body=[];js=[];srt=[];n=len(sc)
 def stamp(x):return f'{int(x//3600):02}:{int(x%3600//60):02}:{int(x%60):02},{int(x*1000%1000):03}'
 fx=[]
 if AV:PR.plan(d,sc,timing,t,total,portrait)
 if V2:
  b,j,f=S2.cold_open(d,next((x.get('big') for x in sc if x.get('kind')=='hook'),''));body.append(b);js+=j;fx+=f
  for g,(gs,pa,nx) in enumerate(gaps):
   b,j,f=S2.chapter(g,gs,CH,pa,nx);body.append(b);js+=j;fx+=f
  tip=d.get('tip') or next((str(x['items'][0]) for x in sc if x.get('kind') in ('steps','list') and x.get('items')),'')
  if tip and not portrait and n>4:
   ti=min(range(1,n-2),key=lambda k:abs(k-n*.45)+(9 if sc[k].get('kind') in ('hook',) else 0))
   b,j,f=S2.tip_badge(tip[:80],timing[ti][0]+1.0);body.append(b);js+=j;fx+=f
 def captions(wt):
  for c in chunks(wt):
   cs=c[0][1];ce=c[-1][1]+c[-1][2]
   srt.append(f'{len(srt)+1}\n{stamp(cs)} --> {stamp(ce)}\n{" ".join(w for w,_,_ in c)}\n\n')
   cid=f'c{len(srt)}'
   spans=''.join(f'<span class="w" id="{cid}w{j}">{esc(w)}</span> ' for j,(w,_,_) in enumerate(c))
   body.append(f'<div id="{cid}" class="clip cap%s" data-start="{cs:.3f}" data-duration="{ce-cs:.3f}" data-track-index="2">{spans}</div>'%(PR.cap(cs) if AV else ''))
   js.append(f'tl.fromTo("#{cid}",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.18}},{cs:.3f});')
   for j,(w,wt0,wd) in enumerate(c):js.append(f'tl.to("#{cid}w{j}",{{color:"#ffffff",duration:.08}},{wt0:.3f});')
 if V3:
  for g,(gs,pa,nx) in enumerate(gaps):
   b,j,f=S3.chapter(g,gs,CH.index(nx)+1,nx);body.append(b);js+=j;fx+=f
 for i,s in enumerate(sc):
  if V3 and s.get('kind') in S3.KINDS:
   st,dur,L=timing[i];k=s['kind'];wt=S3.words_timed(s['line'],said[i],src.with_name(f'{src.stem}.{idx[i]:02}.wav'));q=S3.settle(S3.cue_times(wt,s.get('cues') or S3.auto_cues(s)),k,st,dur)
   head='' if k=='burst' else f'<div class="chap a">{esc(chap_of(i))}</div>'+('' if k=='write' and s['title'].lower()==s['phrase'].lower() else f'<h1 class="title a">{esc(s["title"])}</h1>')
   body.append(f'<section id="s{i}" class="clip scene x x-k-{k}" data-start="{st:.3f}" data-duration="{dur:.3f}" data-track-index="1"><div class="xv">{S3.picture(s,portrait)}</div>{head}</section>')
   js.append(f'scene3("#s{i}","{k}",{st:.3f},{dur:.3f},{json.dumps(q)});');fx+=S3.sounds(s,st,dur,q);captions(wt);continue
  st,dur,L=timing[i];kind=s.get('kind') if s.get('kind') in KINDS else 'point'
  chap=chap_of(i)  # a scenes file may name its own chapter labels
  vis=KINDS[kind](s)
  head='' if kind=='hook' else f'<div class="chap a">{idx[i]:02} · {esc(chap)}</div><h1 class="title a">{esc(s["title"])}</h1>'
  body.append(f'<section id="s{i}" class="clip scene k-{kind}" data-start="{st:.3f}" data-duration="{dur:.3f}" data-track-index="1">{head}<div class="vis">{vis}</div>'
   +(f'<div class="hook-topic a">{esc(d["topic"])} <b>· {esc(d.get("strap","5-minute guide"))}</b></div>' if kind=='hook' else '')+'</section>')
  js.append(f'scene("#s{i}",{st:.3f},{dur:.3f});')
  if V2 and S2.spot_class(kind,s):j,f=S2.spotlight(i,st,dur);js+=j;fx+=f
  # captions
  captions(words_timed(s['line'],said[i],L))
 if end:captions(S3.words_timed(d['outro_line'],t+.6,end))
 body.append(f'<section id="outro" class="clip scene outro" data-start="{t:.3f}" data-duration="{total-t:.3f}" data-track-index="1"><img class="logo pop" src="assets/logo.png"><div class="brand a">RankBench</div><div class="url a">therankbench.com</div><div class="sub a"><span class="yt">▶ Subscribe</span><span class="fb">Follow</span></div><div class="tag a">{esc(d.get("outro","Free SEO tools · A new 5-minute guide every day"))}</div></section>')
 js.append(f'outro({t:.3f});')
 if V2:
  fx+=[(t,'whoosh'),(t+.25,'impact'),(t+1.1,'ding')]+[(t+2.6+.7*k,'tick') for k in range(3)]
  print('sound effects:',S2.write_sfx(src.with_name(tag+'.sfx.wav'),fx,total))
 if V3:
  fx+=[(t+.15,'crumple',-16,0),(t+1.0,'logohit',-9,0),(t+1.1,'ding',-13,.2)]
  print('sound effects:',S3.write_sfx(src.with_name(tag+'.sfx.wav'),fx,total))
  src.with_name(tag+'.fx.json').write_text(json.dumps(sorted(fx)))
 page=(Path(__file__).parent/'film-template.html').read_text()
 cuts=json.dumps([{'t':round(timing[i][0],3),'d':round(timing[i][1],3),'k':s.get('kind','point'),**({'x':1} if V3 and s.get('kind') in S3.KINDS else {})} for i,s in enumerate(sc)])
 if V3:page=page.replace('</style>',(Path(__file__).parent/'style3.css').read_text()+'</style>').replace('<script src="assets/transitions.js"></script>','<script src="assets/transitions.js"></script>\n<script src="assets/fx3.js"></script>').replace('function outro(st){','function outro(st){if(window.outro3)outro3(tl,st);')
 page=(page.replace('%CUTS%',cuts).replace('%OUTRO%',f'{t:.3f}').replace('%W%',str(W)).replace('%H%',str(H)).replace('%TOTAL%',f'{total:.3f}')
  .replace('%BODY%','\n'.join(body)).replace('%JS%','\n'.join(js)).replace('%ORIENT%','portrait' if portrait else 'landscape'))
 if AV:page=PR.add(page,AV,d,sc,timing,t,total,src.with_name(tag+'.voice.wav'),film)
 (film/'index.html').write_text(page)
 src.with_name(tag+'.srt').write_text(''.join(srt))
 print(f'{n} scenes, {total:.1f}s')
 return total

def cover(src,portrait=False):
 """A one-second composition used as the thumbnail."""
 d=json.loads(Path(src).read_text());W,H=(1080,1920) if portrait else (1920,1080)
 hook=next((s.get('big') for s in d['scenes'] if s.get('kind') in ('hook','burst') and s.get('big')),'')
 body=(f'<section id="cv" class="clip scene cover" data-start="0" data-duration="1" data-track-index="1">'
  f'<div class="cv-tag">{esc(d.get("strap","The 5-minute guide")).upper()}</div><div class="cv-title">{esc(d["topic"])}</div>'
  f'<div class="cv-sub">{esc(hook)}</div><img class="cv-logo" src="assets/logo.png"></section>')
 page=(Path(__file__).parent/'film-template.html').read_text()
 page=(page.replace('%CUTS%','[]').replace('%OUTRO%','null').replace('%W%',str(W)).replace('%H%',str(H)).replace('%TOTAL%','1')
  .replace('%BODY%',body+'<style>#prog{display:none}</style>').replace('%JS%','').replace('%ORIENT%','portrait' if portrait else 'landscape'))
 (Path(__file__).parent/'film'/'cover.html').write_text(page)

REEL=[0,2,4,14,15,16,29]  # hook, evidence, the fix, the action
if __name__=='__main__':
 if len(sys.argv)>2 and sys.argv[2]=='reel':
  d=json.loads(Path(sys.argv[1]).read_text());n=len(d['scenes'])
  build(sys.argv[1],True,[j for j in d.get('reel',REEL) if j<n],Path(sys.argv[1]).stem+'-reel');cover(sys.argv[1],True)
 else:build(sys.argv[1]);cover(sys.argv[1])

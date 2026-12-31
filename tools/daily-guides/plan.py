from datetime import date
import os,sys,time,urllib.request as req,json,shutil
from pathlib import Path
areas=[
['Business profile audit','Local landing pages','Service area basics','Local review replies','Map listing errors','Business hours audit','Local citations','Location page photos','Local search intent','Branch page links','Contact page checks','Local page titles','Local listing duplicates','Local schema checks','Appointment pages','Local service FAQs','Store locator audit','Holiday opening hours','Local page indexing','Local conversion paths','Location page audit','Local search queries','Local image SEO','Service page audit'],
['Search Console CTR','Internal link audit','Sitemap quality','Crawl vs indexing','Search intent gaps','Redirect chains','Image loading speed','Broken link repair','Duplicate page titles','Canonical signals','Product page SEO','Mobile usability','Orphan pages','Navigation labels','URL migration checks','Content refresh plan','Keyword overlap','Breadcrumb design','Organic traffic dips','Thin category pages','Page speed diagnosis','Search result snippets','Video page SEO','Technical SEO triage']]
business=['a bicycle shop','a wedding photographer','a furniture showroom','a language school','a local bakery','a florist','a plumbing company','a pet groomer','a print shop','a hotel','a tailor','a bookshop','a repair service','a cafe','an art gallery','a cleaning company','a plant nursery','a fitness studio','a toy store','a music school','a stationery store','a museum','a shoe shop']
def call(url,body,headers):
 data=json.dumps(body).encode()
 r=req.urlopen(req.Request(url,data,{'Content-Type':'application/json','User-Agent':'RankBench','Accept':'application/json',**headers}),timeout=240)
 return json.load(r)
KINDS_HELP="""Each scene has a visual layout in "kind" plus that layout's fields. Pick the layout that best SHOWS what the line says, and vary layouts (never the same kind twice in a row):
- hook: {"big": a punchy 4 to 8 word statement of the problem}  (scene 1 of part 1 only, never elsewhere)
- point: {"phrase": a memorable 4 to 9 word takeaway}
- stat: {"value": a short number like "3" or "40%", "label": 3 to 7 words}
- list: {"items": 3 short items of 2 to 5 words}, optional "done": true when all are confirmed
- steps: {"items": 3 short actions of 2 to 4 words, in order}
- compare: {"left_label","left","right_label","right": each 1 to 5 words, "bad": "left" or "right"}
- split: {"left","right": 1 to 3 words each, "label": 3 to 7 words}
- search: {"query": 2 to 5 words, "results": 1 to 3 objects with "title", "meta" (short) and "flag" ("" or one word like Duplicate, Removed, OK)}
- map (ONLY for real-world locations, addresses or map pins): {"wrong": 1 to 3 words, "right": 1 to 3 words, "fixed": true only when the pin is being moved}
- table: {"cols": 3 short headers, "rows": 2 or 3 rows of 3 short cells (differences from row 1 are highlighted)}
- bars: {"label": 2 to 5 words, "labels": 4 or 5 short labels, "values": 4 or 5 numbers}
- quote: {"text": 6 to 14 words a customer might write, "who": short source}
- timeline: {"items": 3 short events of 2 to 5 words}
- form (ONLY when the line is about editing a field in a website, profile or settings form): {"fields": 2 pairs [field name, value]}"""
NEED={'hook':['big'],'point':['phrase'],'stat':['value','label'],'list':['items'],'steps':['items'],'compare':['left','right'],'split':['left','right'],'search':['query','results'],'map':['wrong','right'],'table':['cols','rows'],'bars':['labels','values'],'quote':['text'],'timeline':['items'],'form':['fields']}
def pairs(v):
 """Form fields as [[name, value], ...], whatever shape the writer sent: {"Name":"value"}, [{"label":..,"value":..}], [["Name","value"]] or ["Name"]."""
 if isinstance(v,dict):v=list(v.items())
 out=[]
 for x in v or []:
  if isinstance(x,dict):
   vals=list(x.values());a=x.get('field',x.get('name',x.get('label',vals[0] if vals else '')));b=x.get('value',vals[1] if len(vals)>1 else '')
  elif isinstance(x,(list,tuple)):a,b=(list(x)+['',''])[:2]
  else:a,b=x,''
  out.append([str(a),str(b)])
 return out
def listy(v):
 """A list of short texts, also from a dict or a single string."""
 if isinstance(v,dict):v=list(v.values())
 if isinstance(v,str):v=[v]
 return [x if isinstance(x,str) else ' '.join(map(str,x.values())) if isinstance(x,dict) else str(x) for x in (v or [])]
def shape(sc):
 """Bring every layout's fields to the shape build.py draws, so one odd answer never stops the video."""
 if 'fields' in sc:sc['fields']=pairs(sc['fields'])
 for k in ('items','steps','cols','labels'):
  if k in sc:sc[k]=listy(sc[k])
 if 'results' in sc:
  r=sc['results'];r=[r] if isinstance(r,(dict,str)) else r
  sc['results']=[x if isinstance(x,dict) else {'title':str(x)} for x in (r or [])]
 if 'rows' in sc:
  sc['rows']=[listy(r) if not isinstance(r,list) else [str(c) for c in r] for r in (list(sc['rows'].values()) if isinstance(sc['rows'],dict) else sc['rows'] or [])]
def tidy(x):
 def clean(t):return ' '.join(str(t).replace('|',' ').split())
 x=dict(x)   # some models nest the layout fields: {"kind":"list","fields":{"items":[...]}}
 for key in ('fields','data','props','content','visual','layout','params'):
  if isinstance(x.get(key),dict) and x.get('kind')!='form':x={**x.pop(key),**x}
 if isinstance(x.get('kind'),dict):x={**x.pop('kind'),**x};x['kind']=x.get('kind') or x.get('type')
 if isinstance(x.get(x.get('kind')) if isinstance(x.get('kind'),str) else None,dict):x={**x[x['kind']],**x}
 sc={k:v for k,v in x.items() if k in ('kind','big','phrase','value','label','items','done','steps','left_label','left','right_label','right','bad','query','results','wrong','fixed','cols','rows','labels','values','text','who','fields')}
 sc['title']=clean(x['title']);sc['line']=clean(x['line'])
 k=sc.get('kind')
 try:
  shape(sc)
  assert k in NEED and all(sc.get(f) for f in NEED[k])
  if k=='bars':sc['values']=[float(v) for v in sc['values']]
  json.dumps(sc)
 except Exception:
  sc={'kind':'point','phrase':sc['title'],'title':sc['title'],'line':sc['line']}
 return sc
def ask(prompt,accept):
 """Ask Groq, then Gemini, with fallbacks. accept(raw_text) returns the parsed result or raises."""
 groq=[os.getenv('GROQ_MODEL') or 'openai/gpt-oss-120b','qwen/qwen3.8-27b','openai/gpt-oss-20b']
 gem=[os.getenv('GEMINI_MODEL') or 'gemini-3.5-flash','gemini-3.5-flash-lite']
 tries=[('GROQ',groq[0]),('GEMINI',gem[0]),('GROQ',groq[1]),('GEMINI',gem[1]),('GROQ',groq[2]),('GROQ',groq[0]),('GEMINI',gem[0]),('GROQ',groq[1])]
 for attempt,(vendor,m) in enumerate(tries):
  key=os.getenv(vendor+'_API_KEY')
  if not key:continue
  if attempt>=4:time.sleep(20)
  try:
   if vendor=='GROQ':
    data=call('https://api.groq.com/openai/v1/chat/completions',{'model':m,'messages':[{'role':'user','content':prompt}],'response_format':{'type':'json_object'},'temperature':0.7,'max_completion_tokens':8000,**({'reasoning_effort':'low'} if 'gpt-oss' in m else {})},{'Authorization':'Bearer '+key})
    raw=data['choices'][0]['message']['content']
   else:
    raw=call('https://generativelanguage.googleapis.com/v1beta/models/'+m+':generateContent',{'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'responseMimeType':'application/json'}},{'x-goog-api-key':key})['candidates'][0]['content']['parts'][0]['text']
   raw=raw.strip().removeprefix('```json').removeprefix('```').removesuffix('```')
   return accept(raw)
  except Exception as err:
   detail=''
   try:detail=err.read().decode()[:200]
   except Exception:detail=str(err)[:200]
   print(vendor,m,'attempt failed',type(err).__name__,getattr(err,'code',''),detail)
 raise RuntimeError('Script generation failed. Check provider quota, keys and model names.')
def generate(topic,case,angle,source=None):
 rows=[]
 src=(f"""Base the whole guide on the ideas in this source transcript (machine-translated to English). Keep its main points and advice, add the fictional worked example, but write everything in your own words: never quote it, and never mention the source, its presenter or that it is a remake.
SOURCE: {source[:9000]}
""" if source else '')
 for part in range(3):
  prompt=src+f"""Write ten scenes for part {part+1} of a three-part, five-minute RankBench English video tutorial on {topic} for {case}. Focus on {angle}. Use one clearly fictional worked example throughout, with concrete made-up names, numbers and addresses. First part shows the problem and collects evidence. Second diagnoses the cause and demonstrates a fix. Last verifies the result, explains limitations, then gives one concrete action the viewer can do today, and the very last scene asks viewers to subscribe on YouTube and follow the page for a new guide every day. {"Scene 1 must be a scroll-stopping hook under 22 words: open with a pointed question or a plain statement of the viewer's problem, never a statistic or percentage, then promise what they will fix by the end. No welcome or greeting. " if part==0 else "No introduction or greeting. "}Build on these earlier scenes: {[r['line'] for r in rows[-3:]]}. Avoid generic filler, repeated points, guaranteed outcomes, invented studies, exact product UI that may change, URLs and Markdown. Never describe RankBench features, dashboards or reports; RankBench is only the channel name. Use plain conversational British English.
{KINDS_HELP}
Return JSON only: an object with key scenes containing exactly ten objects, each with title (a specific 2 to 5 word phrase), line (one natural spoken passage of 18 to 26 words, no labels or formatting), kind, and that kind's fields."""
  def accept(raw):
   got=json.loads(raw);got=got.get('scenes',got) if isinstance(got,dict) else got
   batch=[tidy(x) for x in got if isinstance(x,dict) and x.get('title') and x.get('line')][:10]
   if len(batch)<10:raise ValueError(f'only {len(batch)} usable scenes: '+raw[:160].replace(chr(10),' '))
   for x in batch:
    x['title']=x['title'][:60]
    if not 8<=len(x['line'].split())<=40:raise ValueError(f"line length {len(x['line'].split())} words")
   if len(set(x['line'] for x in rows+batch))!=len(rows)+10:raise ValueError('repeated line')
   return batch
  rows.extend(ask(prompt,accept))
 for j,x in enumerate(rows):
  if j and x['kind']=='hook':rows[j]={'kind':'point','phrase':x.get('big') or x['title'],'title':x['title'],'line':x['line']}
 return rows
def plan(day,i):
 n=(date.fromisoformat(day)-date(2026,12,13)).days
 index=n%len(areas[i])
 topic=areas[i][index]
 case=business[(n+i*7)%len(business)]
 angle=['first diagnosis','before and after','common mistakes','weekly audit','prioritisation'][(n//24+i)%5]
 style=(n+i*1)%4
 music='Horizon'  # user: same music as the approved sample on every video
 if n==0:return ['Google Business Profile','Search Console CTR'][i],['a bakery','a laptop guide'][i],angle,i,music
 return topic,case,angle,style,music
if __name__=='__main__':
 day=sys.argv[1];i=int(sys.argv[2])
 if os.getenv('FORMAT','review')=='review':   # owner, 2026-12-30: GitHub, Claude, ChatGPT, skill and connector reviews; FORMAT=seo brings the SEO guides back
  import review
  if os.getenv('RB_STYLE')=='v3':import script3;review.make(day,i,ask,script3.tidy,script3.HELP)   # mixed styles have their own pictures
  else:review.make(day,i,ask,tidy,KINDS_HELP)
  sys.exit()
 topic,case,angle,style,music=plan(day,i)
 if os.getenv('HOT_TOPICS','1')!='0':  # user: make the videos on hot topics (news + most searched)
  import hot
  h=hot.pick(i,ask)
  if h:topic,angle=h[0],(h[1] or angle)
 print('Topic:',topic,'| case:',case,'| angle:',angle)
 stem=f'rankbench-{day}-{i+1}'
 scenes=generate(topic,case,angle)
 Path(stem+'.json').write_text(json.dumps({'topic':topic,'case':case,'scenes':scenes},indent=1))
 with open(os.environ['GITHUB_ENV'],'a') as f:print(f'STEM={stem}\nTOPIC={topic}\nSTYLE={style}\nMUSIC={music}\nDAYN={(date.fromisoformat(day)-date(2026,12,13)).days}',file=f)
 Path(stem+'.caption').write_text(f'{topic} | A practical guide for {case}.\n\nFollow the worked example and try the final check on your own website. Subscribe for a new guide every day.\nhttps://therankbench.com/\n#SEO #RankBench')

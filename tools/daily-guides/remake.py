# Remake any video (any language) as a RankBench guide in the house style.
# Usage: python remake.py SOURCE_VIDEO STEM
# Translates the speech to English with Groq Whisper (falls back to Gemini),
# then writes STEM.json (scenes) and STEM.caption for the normal render steps.
import os,sys,json,base64,subprocess as sp,uuid,urllib.request as req
from pathlib import Path
import plan

src,stem=sys.argv[1],sys.argv[2]
audio=Path(stem+'.src.mp3')
sp.run(['ffmpeg','-v','error','-y','-i',src,'-vn','-ac','1','-ar','16000','-b:a','32k',str(audio)],check=True)

def groq_translate():
 key=os.environ['GROQ_API_KEY'];b='----rb'+uuid.uuid4().hex
 body=(f'--{b}\r\nContent-Disposition: form-data; name="model"\r\n\r\nwhisper-large-v3\r\n'
       f'--{b}\r\nContent-Disposition: form-data; name="response_format"\r\n\r\ntext\r\n'
       f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n').encode()+audio.read_bytes()+f'\r\n--{b}--\r\n'.encode()
 r=req.urlopen(req.Request('https://api.groq.com/openai/v1/audio/translations',body,{'Authorization':'Bearer '+key,'Content-Type':'multipart/form-data; boundary='+b,'User-Agent':'RankBench'}),timeout=300)
 return r.read().decode().strip()

def gemini_translate():
 key=os.environ['GEMINI_API_KEY'];m=os.getenv('GEMINI_MODEL') or 'gemini-3.5-flash'
 d=plan.call('https://generativelanguage.googleapis.com/v1beta/models/'+m+':generateContent',
  {'contents':[{'parts':[{'inline_data':{'mime_type':'audio/mpeg','data':base64.b64encode(audio.read_bytes()).decode()}},{'text':'Translate everything said in this audio into plain English prose. Output only the translation.'}]}]},{'x-goog-api-key':key})
 return d['candidates'][0]['content']['parts'][0]['text'].strip()

text=''
for f in (groq_translate,gemini_translate):
 try:
  text=f()
  if len(text.split())>40:break
 except Exception as e:print(f.__name__,'failed',type(e).__name__,getattr(e,'code',''),str(e)[:200])
if len(text.split())<=40:raise SystemExit('Could not get a usable English transcript.')
Path(stem+'.source.txt').write_text(text)
print('Transcript words:',len(text.split()))

def accept(raw):
 j=json.loads(raw);t=' '.join(str(j['topic']).split());c=' '.join(str(j['case']).split())
 assert 2<=len(t)<=40 and 3<=len(c)<=40;return t,c
topic,case=plan.ask(f"""Here is a transcript of a video (translated to English). Give a short title for the SEO topic it teaches (2 to 5 words, Title case, like "Map listing errors") and a fictional small business that would make a good worked example (like "a local bakery"). Return JSON only: {{"topic": ..., "case": ...}}.
TRANSCRIPT: {text[:6000]}""",accept)
print('Topic:',topic,'| Example:',case)
scenes=plan.generate(topic,case,'the main points of the source',source=text)
Path(stem+'.json').write_text(json.dumps({'topic':topic,'case':case,'scenes':scenes},indent=1))
Path(stem+'.caption').write_text(f'{topic} | A practical guide for {case}.\n\nFollow the worked example and try the final check on your own website.\nhttps://therankbench.com/\n#SEO #RankBench')
if os.getenv('GITHUB_ENV'):
 with open(os.environ['GITHUB_ENV'],'a') as f:print(f'STEM={stem}\nTOPIC={topic}\nMUSIC=Horizon\nDAYN=0',file=f)

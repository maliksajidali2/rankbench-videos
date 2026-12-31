# Narrate each scene with Kokoro (George, British English) and write one WAV per scene.
import json,os,sys,wave
from pathlib import Path
import numpy as np
if os.getenv('OFFLINE')=='1':import offline  # blocks network inside CI
import onnxruntime as ort
from kokoro_onnx import Kokoro
opt=ort.SessionOptions()
opt.intra_op_num_threads=min(4,len(os.sched_getaffinity(0)))
opt.inter_op_num_threads=1
k=Kokoro.from_session(ort.InferenceSession('/tmp/kokoro-v1.0.onnx',sess_options=opt,providers=['CPUExecutionProvider']),'/tmp/voices-v1.0.bin')
p=Path(sys.argv[1]);d=json.loads(p.read_text())
fix={'SEO':'S E O','CTR':'C T R','URL':'U R L','URLs':'U R Ls','UTM':'U T M','HTML':'H T M L'}
for i,s in enumerate(d['scenes']+([{'line':d['outro_line']}] if d.get('outro_line') else [])):   # the closing line is one extra scene
 out=p.with_name(f'{p.stem}.{i:02}.wav')
 if out.exists():continue
 txt=' '.join(fix.get(w,w) for w in s['line'].split())
 a,sr=k.create(txt,voice='bm_george',speed=1.0,lang='en-gb')
 assert sr==24000 and 1.5<len(a)/sr<25 and np.std(a)>.001
 # trim leading/trailing silence
 nz=np.where(np.abs(a)>.01)[0];a=a[max(0,nz[0]-480):nz[-1]+2400]
 a=a/max(1e-6,np.abs(a).max())*.89
 with wave.open(str(out),'wb') as f:
  f.setparams((1,2,24000,0,'NONE','NONE'));f.writeframes((a*32767).astype('<i2').tobytes())
 print(i,round(len(a)/sr,2),flush=True)

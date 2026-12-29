import ctypes as c, random, wave, sys,os
import numpy as np
from pathlib import Path
lib=c.CDLL('libfluidsynth.so.3')
P=c.c_void_p
lib.new_fluid_settings.restype=P
lib.new_fluid_synth.restype=P
cfg=P(lib.new_fluid_settings())
rate=32000
lib.fluid_settings_setnum(cfg,b'synth.sample-rate',c.c_double(rate))
lib.fluid_settings_setnum(cfg,b'synth.gain',c.c_double(.55))
lib.fluid_settings_setint(cfg,b'synth.chorus.active',1)
lib.fluid_settings_setint(cfg,b'synth.cpu-cores',1)
syn=P(lib.new_fluid_synth(cfg))
sf=b'/usr/share/sounds/sf2/FluidR3_GM.sf2' if os.path.exists('/usr/share/sounds/sf2/FluidR3_GM.sf2') else b'/usr/share/sounds/sf2/TimGM6mb.sf2'
assert lib.fluid_synth_sfload(syn,sf,1)>=0
L=float(sys.argv[2]) if len(sys.argv)>2 else 300.0
styles=['Horizon','AfterHours','Daybreak','Momentum']
s=styles.index(sys.argv[1]);rng=random.Random(735+s)
for ch,pr in enumerate([[0,48,42,45,11,46],[4,32,26,11,89,0],[24,33,0,48,9,25],[12,33,4,50,98,25]][s]):
 lib.fluid_synth_program_change(syn,ch,pr)
 lib.fluid_synth_cc(syn,ch,10,[54,64,73,48,85,69][ch])
 lib.fluid_synth_cc(syn,ch,91,[53,18,43,51,69,43][ch])
b=60/[80,88,96,104][s]
chords=[(38,[54,57,61,64]),(33,[52,57,59,61]),(35,[54,57,61,62]),(31,[50,54,57,59]),(40,[55,59,62,66]),(42,[54,57,61,64]),(37,[52,57,59,61])]
seqs=[[2,3,0,1,2,3,4,1],[4,1,0,2,4,1,0,0],[0,6,2,3,0,1,3,0],[2,5,3,1,2,0,4,1]]
events=[]
def play(ch,key,t,d,v):
 pos=max(0,round((t*b+rng.uniform(-.009,.009))*rate));end=pos+int(d*b*rate)
 if pos>(L-2.6)*rate:return
 events.extend([(pos,ch,key,max(1,v+rng.randrange(-3,4))),(end,ch,key,0)])
def drums(t,bar):
 for k in range(8):
  if s==1:dt=.07*(k%2)
  else:dt=0
  if s==3 or k%2:play(9,42 if s!=2 else 70,t+k/2+dt,.14,28 if k%2 else 21)
 for x in [[0,2],[0,2.5],[0,2],[0,1.5,2.5]][s]:play(9,36,t+x,.31,49 if s!=3 else 63)
 for x in [1,3]:play(9,37 if s!=3 else 38,t+x+.02,.16,35)
for bar in range(round(L/4/b)):
 t=bar*4;u=bar%8;section=bar//8
 seq=seqs[s]
 idx=seq[u] if section%3!=1 else [3,0,4,2,3,0,1,1][u]
 if bar==round(L/4/b)-1:idx=0
 root,h=chords[idx]
 full=(section%4!=2 or u>=4) and (bar>1 or s in [1,3])
 if s==0:
  play(2,root,t,3.78,40)
  for k,n in enumerate(h):
   play(1,n,t+.02*k,3.91,25+k)
   if k!=2:play(0,n,t+.035*k,2.8,44)
  if u in (0,3,4,6):play(0,h[3]+12,t+.09,2,52)
  if u in (0,4):play(0,h[2]+12,t+1.54,1.65,38)
  if full:
   for k in [0,1.5,2,3.5]:play(3,h[int(k)%3],t+k,.42,37)
   if section%2==0:play(9,36,t,.26,38)
  if u==7:play(5,h[2]+12,t+2.5,1,36)
 elif s==1:
  for k,n in enumerate(h):
   play(0,n,t+.024*k,1.48,52)
   play(0,n,t+2.57+.01*k,.72,41)
  play(1,root,t,1.8,64);play(1,root+7,t+2,1.13,53)
  if u%2==0:
   play(2,h[3]+12,t+1.54,.8,42);play(2,h[2]+12,t+2.58,1.24,39)
  if u==3:play(3,h[1]+12,t+3,.7,35)
 elif s==2:
  for k,n in enumerate([root+12,h[1],h[2],h[3],h[0],h[1],h[3],h[2]]):
   play(0,n,t+.5*k,.91,60 if k%4==0 else 47)
  play(1,root,t,1.8,49);play(1,root+7,t+2,1.65,43)
  if full:
   for n in h[:3]:play(3,n,t,3.86,23)
  if u%2==0:
   for k,n in enumerate([h[3]+12,h[2]+12,h[1]+12]):play(2,n,t+[.02,1.54,2.04][k],1.36,[47,37,45][k])
 else:
  for n in h:play(3,n,t,3.82,26)
  for k in range(8):
   if k in (3,6) and section%2:continue
   play(0,h[[0,2,1,3,2,1,0,2][k]],t+k*.5,.36,51 if k%3==0 else 37)
  for k in [0,1.52,2.51]:play(1,root,t+k,.84,56)
  if u in [0,4,6]:
   for k in range(2):play(2,h[3-k]+12,t+1.5*k,1.4,46)
 if full and s and not (u==7 and section%2):drums(t,bar)
pos=0
with wave.open(styles[s]+'.wav','wb') as f:
 f.setparams((2,2,rate,0,'NONE','NONE'))
 for end,ch,n,v in sorted(events+[(int(L*rate),0,0,0)]):
  end=min(int(L*rate),end)
  if end>pos:
   samples=np.empty((end-pos,2),np.int16);p=P(samples.ctypes.data)
   lib.fluid_synth_write_s16(syn,end-pos,p,0,2,p,1,2)
   f.writeframesraw(samples.tobytes());pos=end
  if v:lib.fluid_synth_noteon(syn,ch,n,v)
  else:lib.fluid_synth_noteoff(syn,ch,n)

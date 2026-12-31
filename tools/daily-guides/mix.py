# Mix narration with a music bed under the silent HyperFrames render.
# Usage: python mix.py STEM BODY.mp4 MUSIC_NAME DAY_INDEX
# If tools/daily-guides/music/ holds any .mp3/.wav/.m4a tracks (royalty-free),
# one is picked by day; otherwise the generated MUSIC_NAME.wav from tracks.py is used.
import os,sys,re,json,subprocess as sp
from pathlib import Path
stem,body,music,day=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4])
here=Path(__file__).parent
def ff(*a):sp.run(['ffmpeg','-v','error','-y',*a],check=True)
def dur(p):return float(json.loads(sp.check_output(['ffprobe','-v','error','-show_format','-of','json',p]))['format']['duration'])
T=dur(body)
lib=sorted(p for p in (here/'music').glob('*') if p.suffix.lower() in ('.mp3','.wav','.m4a','.ogg')) if (here/'music').is_dir() else []
src=str(lib[day%len(lib)]) if lib else music+'.wav'
print('music:',Path(src).name)
p=sp.run(['ffmpeg','-hide_banner','-i',src,'-af','ebur128','-f','null','-'],stderr=sp.PIPE,text=True)
l=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',p.stderr)[-1])
g=(f"[1:a]aresample=48000,highpass=f=70,acompressor=threshold=0.1:ratio=2.5:attack=8:release=120,asplit=2[vc][ctrl];"
   f"[vc]pan=stereo|c0=c0|c1=c0[v];"
   f"[2:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={T:.3f},volume={-27-l:.2f}dB,afade=in:d=1.5,afade=out:st={T-4:.3f}:d=4[m];"
   f"[m][ctrl]sidechaincompress=threshold=0.03:ratio=3:attack=40:release=600[mus];"
   f"[v][mus]amix=inputs=2:normalize=0:duration=longest,atrim=duration={T:.3f},loudnorm=I=-15:TP=-1.5:LRA=9[a]")
sfx=Path(stem+'.sfx.wav').exists()   # new style: synthesised sound effects track
if sfx:g=g.replace('[v][mus]amix=inputs=2','[3:a]aresample=48000,aformat=channel_layouts=stereo,volume='+os.getenv('SFX_VOLUME','0.55')+'[fx];[v][mus][fx]amix=inputs=3')
if os.getenv('SFX_VOLUME'):g=g.replace('LRA=9[a]','LRA=9,aresample=192000,alimiter=limit=0.7:level=0:latency=1,aresample=48000[a]')   # mixed styles: catch peaks from the louder effects
ff('-i',body,'-i',stem+'.voice.wav','-stream_loop','-1','-i',src,*(['-i',stem+'.sfx.wav'] if sfx else []),'-filter_complex',g,'-map','0:v','-map','[a]',
   '-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','-shortest',stem+'.mp4')
assert abs(dur(stem+'.mp4')-T)<0.3
print(stem+'.mp4',round(T,1),'s')

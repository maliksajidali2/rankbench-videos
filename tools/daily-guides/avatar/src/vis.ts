import {readFileSync,writeFileSync} from 'fs';import {parseVisemeModel} from './visemeModel';import {VisemeDetector} from './visemeDetector';import {buildSegments} from './coarticulation';
const [,,wav,model,out]=process.argv;const b=readFileSync(wav);let o=12,sr=24000,d:any;while(o<b.length){const id=b.toString('ascii',o,o+4),n=b.readUInt32LE(o+4);if(id==='fmt ')sr=b.readUInt32LE(o+12);if(id==='data'){d=b.subarray(o+8,o+8+n);break}o+=8+n}
const f=new Float32Array(d.length/2);for(let i=0;i<f.length;i++)f[i]=d.readInt16LE(i*2)/32768;
const mb=readFileSync(model);const ev:any[]=[];const det=new VisemeDetector(parseVisemeModel(mb.buffer.slice(mb.byteOffset,mb.byteOffset+mb.length) as ArrayBuffer),sr,0,(e)=>ev.push(e));det.push(f);det.flush();
const S=buildSegments(ev);writeFileSync(out,JSON.stringify(S.map(s=>[s.viseme,Math.round(s.start),Number.isFinite(s.end)?Math.round(s.end):Math.round(s.start+100),s.lipHeavy?1:0,s.level])));console.log('mouth shapes:',S.length);

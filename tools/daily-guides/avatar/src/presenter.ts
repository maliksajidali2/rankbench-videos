// Presenter shared logic: everything is a pure function of the composition time.
type Seg={viseme:string,start:number,end:number,lipHeavy:boolean,level:number};
import {mouthAt} from './coarticulation';
const A=(window as any).__AV;const segs:Seg[]=A.segs.map((s:any)=>({viseme:s[0],start:s[1],end:s[2],lipHeavy:!!s[3],level:s[4]}));
export const cl=(x:number)=>Math.min(1,Math.max(0,x)),sm=(x:number)=>{x=cl(x);return x*x*(3-2*x)};
const hash=(n:number)=>{const s=Math.sin(n*127.1+3.7)*43758.5453;return s-Math.floor(s)};
const noise=(t:number,k:number)=>{const i=Math.floor(t),f=sm(t-i);return (hash(i+k*91)*(1-f)+hash(i+1+k*91)*f)*2-1};
export function state(t:number){
 // average three nearby moments so the mouth glides instead of snapping
 const ms=t*1000,near=segs.filter(s=>s.end>ms-400&&s.start<ms+400);const v:Record<string,number>={};
 for(const [dt,w] of [[-28,.25],[0,.5],[28,.25]])for(const [k,x] of Object.entries(mouthAt(near,ms+dt)))v[k]=(v[k]||0)+x*w;
 let talk=0;for(const s of near)if(s.viseme!=='sil')talk=Math.max(talk,sm((ms-s.start+160)/160)*sm((s.end-ms+300)/300));
 // blinks: one in every 3 s slot, at a fixed pseudo-random moment
 let blink=0;for(const i of [Math.floor(t/3),Math.floor(t/3)-1]){const a=i*3+hash(i)*2.6,p=(t-a)/.2;if(p>0&&p<1)blink=Math.max(blink,p<.35?p/.35:1-(p-.35)/.65)}
 const yaw=noise(t*.55,1)*.55+noise(t*1.3,2)*.25*talk,pitch=noise(t*.6,3)*.3+noise(t*2.1,4)*.4*talk,roll=noise(t*.45,5)*.6+noise(t*1.1,6)*.3*talk;
 const brow=sm(noise(t*.9,7)*1.6)*talk;const gi=Math.floor(t/2.2),gaze=[noise(gi,8)>.35?(noise(gi,9)*.8):0,0];
 const g=(A.gest||[]).map((g:any)=>({...g,k:sm((t-g.t)/.38)*sm((g.t+g.d-t)/.38)})).filter((g:any)=>g.k>0)[0];
 const show=A.shows.find((s:any)=>t>=s.t-.001&&t<s.t+s.d);
 return {t,v,talk,blink,yaw,pitch,roll,brow,gaze,g,show,breath:Math.sin(t*1.7)};
}
export type St=ReturnType<typeof state>;
export function run(draw:(s:St)=>void,ready:Promise<any>){
 const el=document.getElementById('avatar')!,body=document.getElementById('avbody')!;let last=-1;
 const place=(s:St)=>{const h=s.show;if(!h){el.style.visibility='hidden';return}
  el.style.visibility='visible';el.className=h.m;const a=h.m==='big'?.5:.4,i=1-Math.pow(1-cl((s.t-h.t)/a),3),o=sm((s.t-(h.t+h.d-.3))/.3);
  body.style.transform=h.m==='big'?`translateY(${(1-i)*820+o*900}px)`:`scale(${Math.max(.001,i*(1-o))})`};
 const go=(t:number,force=false)=>{if(t===last&&!force)return;last=t;const s=state(t);place(s);if(s.show)draw(s)};
 window.addEventListener('hf-seek',(e:any)=>go(e.detail.time));const w=window as any;w.__onTime=w.__onTime||[];w.__onTime.push((t:number)=>go(t));
 w.__hf=w.__hf||{};w.__hf.buildReady=w.__hf.buildReady||{};w.__hf.buildReady.avatar=ready.then(()=>go(Math.max(0,last),true));
}

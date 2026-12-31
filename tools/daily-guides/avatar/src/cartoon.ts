// "Ben": our own cartoon presenter, drawn in code (SVG).
import {run,St,sm} from './presenter';
const LOOK:any=(window as any).__AV.look||{};
const A=(window as any).__AV,T=A.theme||LOOK.theme||{hood:'#2457e6',hoodD:'#1a3fb0',hoodL:'#4a7bff',acc:'#ef4a3c',cord:'#ffffff'};
const [SK,SKD,SKL]=LOOK.skin||['#e9ae85','#cf8b62','#f6c6a2'],[HR,HRL]=LOOK.hair||['#2a1c1a','#4a322c'];
const hs=LOOK.hairStyle||'quiff',beard=LOOK.beard??'full',wear=LOOK.wear||'hoodie',glasses=LOOK.glasses??true;
const HAIR:Record<string,string>={
 side:`<path d="M262 326 C240 240 262 150 330 116 C400 84 500 96 530 168 C548 220 546 280 538 326 C530 296 528 262 520 232 C450 236 390 214 348 176 C330 214 296 236 280 250 C270 276 268 300 262 326Z" fill="url(#ahr)"/><path d="M356 134 C410 112 470 122 502 160" stroke="${HRL}" stroke-width="11" fill="none" stroke-linecap="round"/>`,
 spiky:`<path d="M262 326 C246 262 248 200 276 164 L270 118 L318 134 L330 82 L374 116 L404 66 L434 112 L480 82 L486 132 L534 126 L522 170 C550 214 548 276 538 326 C532 290 526 262 512 240 C470 214 440 226 400 212 C360 226 320 216 288 240 C272 268 268 296 262 326Z" fill="url(#ahr)"/>`,
 curly:`<g fill="url(#ahr)">${[[276,236,34],[270,190,38],[300,146,42],[346,112,44],[400,98,46],[454,112,44],[500,146,42],[530,190,38],[524,236,34],[330,176,44],[400,160,56],[470,176,44],[366,200,30],[436,200,30]].map(c=>`<circle cx="${c[0]}" cy="${c[1]}" r="${c[2]}"/>`).join('')}</g><g stroke="${HRL}" stroke-width="7" fill="none" stroke-linecap="round"><path d="M322 128 q18 -18 38 -4 M392 92 q20 -14 36 4 M468 124 q18 -8 28 12 M290 180 q8 -18 26 -14"/></g>`,
 cap:`<path d="M264 330 C256 296 258 262 268 236 L532 236 C542 262 544 296 536 330 C528 300 522 276 514 256 L288 256 C276 278 270 304 264 330Z" fill="${HR}"/><path d="M256 236 C250 130 320 82 400 82 C480 82 550 130 544 236 C450 214 350 214 256 236Z" fill="${T.acc}"/><path d="M400 82 C380 120 374 170 376 218" stroke="#0003" stroke-width="6" fill="none"/><path d="M250 240 C330 204 470 204 550 240 C566 262 548 272 530 266 C450 244 350 244 270 266 C252 272 234 262 250 240Z" fill="#b92f25"/><circle cx="400" cy="82" r="11" fill="#b92f25"/>`};
const PHONES=`<path d="M250 330 C226 60 574 60 550 330" stroke="#1a2236" stroke-width="22" fill="none"/><rect x="222" y="296" width="54" height="104" rx="26" fill="#1a2236"/><rect x="524" y="296" width="54" height="104" rx="26" fill="#1a2236"/><rect x="230" y="316" width="16" height="64" rx="8" fill="${T.acc}"/><rect x="554" y="316" width="16" height="64" rx="8" fill="${T.acc}"/>`;
const TORSO='M96 1010 C96 800 130 706 262 662 C312 646 330 640 344 626 C360 690 440 690 456 626 C470 640 488 646 538 662 C670 706 704 800 704 1010Z';
const WEAR:Record<string,string>={
 blazer:`<path d="${TORSO}" fill="url(#ah)"/><path d="M330 634 L400 860 L470 634 C452 690 348 690 330 634Z" fill="#f4f7fc"/><path d="M338 622 L320 660 L372 730 L400 690Z M462 622 L480 660 L428 730 L400 690Z" fill="#dfe7f5"/><path d="M318 642 L262 668 L250 770 L300 780 L272 806 L396 1010 L404 1010 L400 866Z" fill="${T.hoodL}"/><path d="M482 642 L538 668 L550 770 L500 780 L528 806 L404 1010 L400 866Z" fill="${T.hoodL}"/><path d="M400 866 L400 1010" stroke="${T.hoodD}" stroke-width="6"/><circle cx="422" cy="950" r="9" fill="${T.hoodD}"/><path d="M548 850 L610 838 L606 862 L552 872Z" fill="${T.acc}"/>`,
 waistcoat:`<path d="${TORSO}" fill="#eef2fa"/><path d="M344 626 C352 676 372 690 400 692 C428 690 448 676 456 626 L474 640 C470 700 440 726 400 728 C360 726 330 700 326 640Z" fill="#d3dcee"/><path d="M400 728 L400 800" stroke="#b9c6de" stroke-width="7"/><path d="M322 644 L236 676 C216 780 214 900 222 1010 L398 1010 L398 800Z M478 644 L564 676 C584 780 586 900 578 1010 L402 1010 L402 800Z" fill="url(#ah)"/><path d="M400 806 L400 1010" stroke="${T.hoodD}" stroke-width="5"/>${[850,910,970].map(y=>`<circle cx="418" cy="${y}" r="9" fill="${T.acc}"/>`).join('')}<path d="M494 822 L556 812 L556 830 L496 840Z" fill="${T.hoodD}"/>`,
 tee:`<path d="${TORSO}" fill="url(#ah)"/><path d="M326 640 C340 716 460 716 474 640 L456 626 C440 690 360 690 344 626Z" fill="${T.hoodL}"/><circle cx="400" cy="850" r="52" fill="#fff" opacity=".12"/><path d="M382 822 L382 878 L430 850Z" fill="#fff"/>`};

const box=document.getElementById('avbody')!;
box.innerHTML=`<svg viewBox="0 0 800 1000" xmlns="http://www.w3.org/2000/svg"><defs>
<linearGradient id="ah" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${T.hoodL}"/><stop offset=".5" stop-color="${T.hood}"/><stop offset="1" stop-color="${T.hoodD}"/></linearGradient>
<linearGradient id="ask" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="${SKL}"/><stop offset=".55" stop-color="${SK}"/><stop offset="1" stop-color="${SKD}"/></linearGradient>
<linearGradient id="ahr" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${HRL}"/><stop offset=".6" stop-color="${HR}"/></linearGradient>
<linearGradient id="agl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".38"/><stop offset=".45" stop-color="#fff" stop-opacity=".04"/></linearGradient>
<clipPath id="afc"><path d="M268 330 C262 180 330 130 400 130 C470 130 538 180 532 330 C530 440 486 540 400 540 C314 540 270 440 268 330Z"/></clipPath><clipPath id="amc"><path id="amcp"/></clipPath>
<clipPath id="ael"><ellipse cx="338" cy="338" rx="31" ry="34"/></clipPath><clipPath id="aer"><ellipse cx="462" cy="338" rx="31" ry="34"/></clipPath></defs>
<g id="aB">
 <g id="armB"></g>
 ${wear==='hoodie'?`<path d="M250 690 C230 600 300 560 400 560 C500 560 570 600 550 690 C520 740 280 740 250 690Z" fill="${T.hoodD}"/>`:''}
 <path d="M340 500 L340 640 C360 690 440 690 460 640 L460 500Z" fill="${SKD}"/><path d="M340 545 C370 590 430 590 460 545 L460 500 L340 500Z" fill="#a9643f" opacity=".55"/>
 ${wear!=='hoodie'?WEAR[wear]:`<path d="M96 1010 C96 800 130 706 262 662 C312 646 330 640 344 626 C360 690 440 690 456 626 C470 640 488 646 538 662 C670 706 704 800 704 1010Z" fill="url(#ah)"/>
 <path d="M344 626 C300 640 262 668 262 700 C290 780 360 800 400 806 C440 800 510 780 538 700 C538 668 500 640 456 626 C452 690 420 716 400 720 C380 716 348 690 344 626Z" fill="${T.hoodL}"/>
 <path d="M344 626 C348 690 380 716 400 720 C420 716 452 690 456 626 C462 700 430 744 400 752 C370 744 338 700 344 626Z" fill="${T.hoodD}"/>
 <path d="M352 778 C350 830 346 860 350 900" stroke="${T.cord}" stroke-width="9" stroke-linecap="round" fill="none"/><path d="M448 778 C450 820 456 850 450 880" stroke="${T.cord}" stroke-width="9" stroke-linecap="round" fill="none"/>
 <rect x="343" y="892" width="14" height="30" rx="6" fill="${T.acc}"/><rect x="443" y="872" width="14" height="30" rx="6" fill="${T.acc}"/>`}
 <path d="M190 1010 C196 930 190 880 178 840" stroke="${T.hoodD}" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M610 1010 C604 930 610 880 622 840" stroke="#12308c" stroke-width="7" fill="none" stroke-linecap="round"/>
 ${T.logo?`<image href="${T.logo}" x="500" y="836" width="84" height="84"/>`:''}
</g>
<g id="aH">
 <g id="aE"><ellipse cx="262" cy="350" rx="28" ry="42" fill="${SK}"/><ellipse cx="538" cy="350" rx="28" ry="42" fill="${SKD}"/><path d="M252 335 C264 338 266 360 256 370 M548 335 C536 338 534 360 544 370" stroke="#a9643f" stroke-width="6" fill="none" stroke-linecap="round"/></g>
 <path d="M268 330 C262 180 330 130 400 130 C470 130 538 180 532 330 C530 440 486 540 400 540 C314 540 270 440 268 330Z" fill="url(#ask)"/>
 <g clip-path="url(#afc)"><g id="aBd">${beard==='full'?`<path d="M250 350 C280 380 284 430 316 432 C350 430 366 412 400 412 C434 412 450 430 484 432 C516 430 520 380 550 350 L560 570 L240 570Z" fill="${HR}"/><path id="aCh" d="M322 470 C340 440 460 440 478 470 C470 508 430 512 400 512 C370 512 330 508 322 470Z" fill="${HR}"/>`:beard==='short'?`<path d="M256 370 C282 420 296 452 330 452 C346 436 366 424 400 424 C434 424 454 436 470 452 C504 452 518 420 544 370 L556 570 L244 570Z" fill="${HR}" opacity=".42"/>`:beard==='goatee'?`<path d="M334 442 C350 412 384 412 400 420 C416 412 450 412 466 442 C440 430 420 432 400 434 C380 432 360 430 334 442Z M356 486 C370 478 430 478 444 486 C444 530 424 545 400 545 C376 545 356 530 356 486Z" fill="${HR}"/>`:''}</g></g>
 <g id="aF">
  <ellipse cx="300" cy="396" rx="26" ry="15" fill="#e8795f" opacity=".28"/><ellipse cx="500" cy="396" rx="26" ry="15" fill="#e8795f" opacity=".28"/>
  <g clip-path="url(#ael)"><rect x="300" y="300" width="76" height="76" fill="#fff"/><g class="pu"><circle cx="340" cy="340" r="19" fill="#5a3420"/><circle cx="340" cy="340" r="10" fill="#160c08"/><circle cx="347" cy="332" r="6" fill="#fff"/></g><rect class="ld" x="300" y="226" width="76" height="76" fill="${SK}"/></g>
  <g clip-path="url(#aer)"><rect x="424" y="300" width="76" height="76" fill="#fff"/><g class="pu"><circle cx="460" cy="340" r="19" fill="#5a3420"/><circle cx="460" cy="340" r="10" fill="#160c08"/><circle cx="467" cy="332" r="6" fill="#fff"/></g><rect class="ld" x="424" y="226" width="76" height="76" fill="${SKD}"/></g>
  <path class="ll" d="M306 338 Q338 372 370 338" stroke="#5b3524" stroke-width="6" fill="none" stroke-linecap="round"/><path class="ll" d="M430 338 Q462 372 494 338" stroke="#5b3524" stroke-width="6" fill="none" stroke-linecap="round"/>
  <g id="aGl" display="${glasses?'inline':'none'}"><rect x="284" y="288" width="104" height="98" rx="40" fill="url(#agl)" stroke="#141a2c" stroke-width="10"/><rect x="412" y="288" width="104" height="98" rx="40" fill="url(#agl)" stroke="#141a2c" stroke-width="10"/><path d="M388 326 Q400 314 412 326" stroke="#141a2c" stroke-width="10" fill="none"/></g>
  <path id="bl" d="M294 270 Q334 246 374 266" stroke="${HR}" stroke-width="17" fill="none" stroke-linecap="round"/><path id="br" d="M426 266 Q466 246 506 270" stroke="${HR}" stroke-width="17" fill="none" stroke-linecap="round"/>
  <path d="M404 350 C420 378 424 398 400 402" stroke="#b56f49" stroke-width="8" fill="none" stroke-linecap="round"/>
  <g id="aM"><path id="mo" fill="#5c1420"/><g clip-path="url(#amc)"><ellipse id="tg" cx="400" rx="34" ry="20" fill="#e2637000"/><rect id="te" x="340" width="120" height="17" rx="6" fill="#fff"/></g><path id="ml" fill="none" stroke="#b65a4c" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/></g>
 </g>
 <g id="aHr">${hs==='quiff'?`<path d="M262 330 C236 250 250 150 318 110 C350 62 470 58 520 112 C574 150 562 260 538 330 C532 290 528 262 512 236 C480 240 420 232 380 196 C360 226 310 236 288 240 C272 268 268 296 262 330Z" fill="url(#ahr)"/><path d="M318 128 C360 92 450 88 494 126" stroke="#76534a" stroke-width="12" fill="none" stroke-linecap="round" opacity=".7"/><path d="M306 168 C330 146 352 140 372 140" stroke="#76534a" stroke-width="9" fill="none" stroke-linecap="round" opacity=".5"/>`:HAIR[hs]}${LOOK.phones?PHONES:''}</g>
</g>
<g id="armF"></g></svg>`;
if(LOOK.kind==='robot'){const h=box.querySelector('#aH')!,b=box.querySelector('#aB')!;
 b.innerHTML=`<rect x="350" y="540" width="100" height="120" rx="20" fill="#8fa3bf"/><path d="M350 575 H450 M350 605 H450" stroke="#5d7090" stroke-width="8"/><path d="M130 1010 C120 800 190 660 300 640 H500 C610 660 680 800 670 1010Z" fill="url(#arb)"/><path d="M300 640 H500 L470 690 H330Z" fill="#aebfd8"/><circle cx="400" cy="830" r="66" fill="#0e1a36"/><circle cx="400" cy="830" r="66" fill="none" stroke="${T.hoodL}" stroke-width="10"/><path d="M380 798 L380 862 L434 830Z" fill="${T.acc}"/>`;
 h.innerHTML=`<path d="M400 118 L400 60" stroke="#8fa3bf" stroke-width="12"/><circle cx="400" cy="50" r="22" fill="${T.acc}"/><g id="aE"><rect x="196" y="270" width="50" height="130" rx="22" fill="${T.hood}"/><rect x="554" y="270" width="50" height="130" rx="22" fill="${T.hoodD}"/></g><rect x="226" y="116" width="348" height="420" rx="120" fill="url(#arb)"/><rect x="262" y="196" width="276" height="290" rx="84" fill="#0b1530"/><path d="M290 250 C300 222 330 212 360 212" stroke="#fff" stroke-width="10" opacity=".25" fill="none" stroke-linecap="round"/><g id="aF"><g class="re"><ellipse cx="336" cy="318" rx="27" ry="37" fill="#6fe3ff"/><ellipse cx="464" cy="318" rx="27" ry="37" fill="#6fe3ff"/><circle cx="345" cy="304" r="9" fill="#fff"/><circle cx="473" cy="304" r="9" fill="#fff"/></g><g transform="translate(0 -30)"><path id="mo" fill="#6fe3ff" opacity=".28"/><path id="ml" fill="none" stroke="#6fe3ff" stroke-width="11" stroke-linejoin="round" stroke-linecap="round"/></g></g>`;
 box.querySelector('defs')!.insertAdjacentHTML('beforeend','<linearGradient id="arb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".6" stop-color="#dbe4f3"/><stop offset="1" stop-color="#a9b9d3"/></linearGradient>');}
const $=(q:string)=>box.querySelector(q) as SVGElement,$$=(q:string)=>[...box.querySelectorAll(q)] as SVGElement[];
const set=(e:Element|null,o:Record<string,any>)=>{if(e)for(const k in o)e.setAttribute(k,String(o[k]))};
const line=(p:number[][],w:number,c:string)=>`<path d="M${p.map(q=>q.join(' ')).join(' L')}" stroke="${c}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
// hands, drawn around the wrist (0,0), fingers up
const fing=(x:number,y:number,x2:number,y2:number,w=27,c=SK)=>line([[x,y],[x2,y2]],w,c);
const palm=`<rect x="-46" y="-104" width="92" height="104" rx="34" fill="url(#ask)"/>`;
const SL=LOOK.kind==='robot'?['#8fa3bf','#dbe4f3','#aebfd8']:wear==='waistcoat'?['#c3cfe4','#eef2fa','#d3dcee']:[T.hoodD,T.hood,T.hoodL];
const HAND:Record<string,string>={
 palm:fing(-34,-92,-48,-164)+fing(-11,-98,-15,-184)+fing(13,-98,18,-180)+fing(34,-90,50,-156,25)+palm+fing(-36,-40,-80,-88,28)+`<path d="M-20 -52 Q4 -36 26 -58" stroke="${SKD}" stroke-width="5" fill="none" stroke-linecap="round"/>`,
 point:fing(-30,-92,-34,-190,29)+palm+fing(-6,-96,-4,-70,30,SKL)+fing(18,-94,18,-68,29,SKL)+fing(38,-86,36,-62,26,SKL)+fing(-38,-36,-10,-52,28)+`<path d="M8 -88 L8 -62 M28 -86 L27 -60" stroke="${SKD}" stroke-width="4" stroke-linecap="round"/>`,
 thumb:fing(-26,-70,-30,-168,34)+`<rect x="-46" y="-96" width="104" height="96" rx="34" fill="url(#ask)"/>`+[-80,-56,-32,-10].map(y=>fing(12,y,50,y,23,SKL)).join('')};
HAND.wave=HAND.palm;
function arm(s:St){const g=s.g;if(!g||s.show!.m!=='big')return '';
 const sd=g.s||1,k=g.k,w=g.h==='wave'?Math.sin(s.t*9)*14:Math.sin(s.t*3.1)*3;
 // shoulder fixed; the wrist travels from below the frame to its pose; the elbow follows from the two bone lengths
 const el=[400+sd*268,1010+(1-k)*60],to=(({palm:[400+sd*292,742],point:[400+sd*286,748],thumb:[400+sd*262,770],wave:[400+sd*300,716]}) as any)[g.h];
 const wr=[el[0]+(to[0]-el[0])*k,el[1]+260+(to[1]+s.breath*4-el[1]-260)*k];
 const an=Math.atan2(wr[1]-el[1],wr[0]-el[0])*180/Math.PI+90,rot=g.h==='point'?sd*42:g.h==='palm'?sd*14+w:g.h==='wave'?w:-an+sd*6;
 const at=(f:number)=>[wr[0]+(el[0]-wr[0])*f,wr[1]+(el[1]-wr[1])*f],cuff=`stroke-linecap="butt"`;
 if(k<.02)return '';
 return `<g transform="translate(${wr[0]} ${wr[1]}) rotate(${an+rot}) scale(${sd} 1)">${line([[0,26],[0,-30]],64,SKD)}${HAND[g.h]}</g>`
  +line([[400+sd*236,790],el],132,SL[0])+line([[400+sd*232,790],[el[0]-6*sd,el[1]-4]],118,SL[1])
  +line([at(1),at(.12)],128,SL[0]).replace('stroke-linecap="round"',cuff)+line([[at(1)[0]-5*sd,at(1)[1]],[at(.12)[0]-5*sd,at(.12)[1]]],114,SL[1]).replace('stroke-linecap="round"',cuff)+line([at(.02),at(.16)],138,SL[2]).replace('stroke-linecap="round"',cuff);}
const OPEN:Record<string,number>={aa:1,E:.62,I:.42,O:.8,U:.36,RR:.36,CH:.34,SS:.2,TH:.3,DD:.3,nn:.3,kk:.36,FF:.1,PP:0},WIDE:Record<string,number>={aa:.02,E:.2,I:.3,O:-.42,U:-.6,RR:-.3,CH:-.34,SS:.16,PP:-.05,FF:0};
function draw(s:St){
 let op=0,wd=0;for(const k in s.v){op+=(OPEN[k]??.2)*s.v[k];wd+=(WIDE[k]??0)*s.v[k]}op=Math.min(1,op*1.3);const pp=s.v.PP||0,rest=1-s.talk;
 const W=50*(1+wd+.12*rest),H=op*50,y=448,sm1=9+rest*7-Math.max(0,-wd)*10; // corners lift a little: a friendly mouth
 const L=400-W,R=400+W,cy=y-sm1,up=y-H*.24-pp*2,lo=y+4+H;
 const mouth=`M${L} ${cy} C${400-W*.55} ${up} ${400-W*.2} ${up-3} 400 ${up} C${400+W*.2} ${up-3} ${400+W*.55} ${up} ${R} ${cy} C${400+W*.7} ${lo+2} ${400+W*.35} ${lo+6} 400 ${lo+6} C${400-W*.35} ${lo+6} ${400-W*.7} ${lo+2} ${L} ${cy}Z`;
 for(const i of ['#mo','#amcp','#ml'])set($(i),{d:mouth});set($('#te'),{y:up-4,height:H>8?17:12,opacity:op>.12?1:0});set($('#tg'),{cy:lo+2,fill:'#e26370',opacity:op>.3?1:0});
 const lid=226+s.blink*76+(1-s.blink)*8;$$('.ld').forEach(e=>set(e,{y:lid}));$$('.ll').forEach(e=>set(e,{opacity:s.blink>.8?1:0}));
 $$('.pu').forEach(e=>set(e,{transform:`translate(${s.gaze[0]*8+s.yaw*3} ${s.pitch*3})`}));
 $$('.re').forEach(e=>set(e,{transform:`translate(${s.yaw*4+s.gaze[0]*8} ${318*s.blink*.92}) scale(1 ${1-s.blink*.92})`}));
 const b=-s.brow*13;set($('#bl'),{transform:`translate(0 ${b})`});set($('#br'),{transform:`translate(0 ${b*1.15})`});
 const nod=s.pitch*7+op*2;set($('#aH'),{transform:`translate(${s.yaw*7} ${40+s.breath*2.5+nod*.5}) rotate(${s.roll*3.6} 400 560)`});
 set($('#aF'),{transform:`translate(${s.yaw*13} ${nod})`});set($('#aBd'),{transform:`translate(${s.yaw*9} ${nod*.7+op*5})`});set($('#aHr'),{transform:`translate(${s.yaw*4} ${nod*.25})`});set($('#aE'),{transform:`translate(${-s.yaw*6} ${-nod*.5})`});
 set($('#aB'),{transform:`translate(${s.yaw*2} ${s.breath*2.5}) rotate(${s.roll*.7} 400 1000)`});$('#armF').innerHTML=arm(s);
}
if(LOOK.kind==='robot')document.getElementById('avatar')!.dataset.kind='robot';
run(draw,Promise.resolve());

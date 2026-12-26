"""Writes replay.html: a dark dashboard-style replay with the map, the family tree, charts, feed and notices.
Click a T-rex to follow it. Rebuild a replay from a saved run:  python3 viewer.py runs/<run folder>"""
import json
import os
import sys

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>rex-dynasty · replay</title>
<style>
:root{--bg:#0e0e0e;--card:#151515;--line:#242424;--tx:#e8e8e8;--mu:#8b8b8b;--dim:#5c5c5c;
 --rex:#e0703f;--prey:#4aa58a;--gold:#d9a93a;--blue:#4f86e8;--pink:#d97aa0;--red:#e05a48;
 --mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;--sans:-apple-system,"Inter","Helvetica Neue",Arial,sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:13px/1.45 var(--sans)}
.wrap{max-width:1720px;margin:0 auto;padding:0 28px 40px}
header{display:flex;align-items:flex-end;justify-content:space-between;border-bottom:1px solid var(--line);margin-bottom:22px}
nav a{display:inline-block;padding:22px 0 14px;margin-right:30px;color:var(--mu);cursor:pointer;font-size:15px;border-bottom:2px solid transparent}
nav a.on{color:var(--tx);border-color:var(--tx)}
.hr{display:flex;gap:26px;padding-bottom:12px}.hr div{text-align:right}.cap{font:10px var(--mono);letter-spacing:.08em;color:var(--mu);text-transform:uppercase}
.big{font:600 15px var(--mono)}
.card{background:var(--card);border:1px solid var(--line);border-radius:6px}
.grp{margin-bottom:14px}.gh{display:flex;align-items:center;gap:18px;padding:14px 22px;border-bottom:1px solid var(--line)}
.dot{width:9px;height:9px;border-radius:50%;display:inline-block}
.gname{font:600 17px var(--mono)}.st{color:var(--mu)}
.bar{flex:1;height:3px;background:#222;border-radius:2px;margin:0 10px;position:relative}.bar i{position:absolute;left:0;top:0;bottom:0;border-radius:2px}
.gr{font:13px var(--mono);color:var(--mu)}.gr b{color:var(--tx)}
.cells{display:grid;grid-template-columns:repeat(6,1fr)}.cell{padding:12px 22px;border-right:1px solid var(--line)}.cell:last-child{border:0}
.cell .l{color:var(--mu);font-size:12.5px}.cell .v{font:600 23px var(--mono);margin-top:4px}.cell .v small{font-size:12px;color:var(--mu);font-weight:400;margin-left:6px}
.up{color:#7fcf8f}.dn{color:#e07a6b}
.row{display:grid;gap:14px;margin-bottom:14px}.r1{grid-template-columns:auto 1fr}.r2{grid-template-columns:1fr 1fr 1fr}.r3{grid-template-columns:1.1fr 1fr}
.ph{display:flex;justify-content:space-between;align-items:baseline;padding:14px 20px 4px}.pt{font-weight:600}.pt span{color:var(--mu);font-weight:400;margin-left:8px}
.leg{font:12px var(--mono);color:var(--mu)}.leg b{color:var(--tx);font-weight:600}
canvas{display:block}#map{margin:8px 16px 0;cursor:pointer;border-radius:4px}
.ctl{display:flex;align-items:center;gap:10px;padding:10px 16px 14px}
button,select{background:#1c1c1c;border:1px solid #2e2e2e;color:var(--tx);font:12px var(--mono);padding:4px 10px;border-radius:4px;cursor:pointer}
input[type=range]{flex:1;accent-color:var(--rex);height:3px}
#info{padding:6px 20px 16px;overflow:auto;max-height:640px}
.kv{display:grid;grid-template-columns:repeat(5,1fr);border:1px solid var(--line);border-radius:5px;margin:10px 0}
.kv div{padding:8px 12px;border-right:1px solid var(--line)}.kv div:last-child{border:0}.kv .v{font:600 17px var(--mono)}
.say{font:12.5px var(--mono)}.th{color:#b9a3e6;font-style:italic}.res{color:var(--mu)}
.h{padding:7px 0;border-top:1px solid var(--line);font-size:12.5px}.h .ts{font:11.5px var(--mono);color:var(--dim);margin-right:8px}
.feed{padding:4px 20px 14px;max-height:300px;overflow:auto}
.fi{display:grid;grid-template-columns:70px 14px 1fr auto;align-items:baseline;padding:8px 0;border-top:1px solid var(--line);font:12.5px var(--mono)}
.fi:first-child{border:0}.fi .ts{color:var(--mu)}.fi .x{color:var(--dim)}
.no{display:grid;grid-template-columns:70px 1fr;padding:9px 0;border-top:1px solid var(--line);font-size:14px}.no:first-child{border:0}.no .ts{font:12.5px var(--mono);color:var(--mu)}
table{width:100%;border-collapse:collapse;font:12.5px var(--mono)}th{color:var(--mu);font-weight:400;text-align:left;padding:10px 14px;border-bottom:1px solid var(--line)}
td{padding:9px 14px;border-bottom:1px solid var(--line)}tr.cl{cursor:pointer}tr.cl:hover{background:#1b1b1b}
pre{white-space:pre-wrap;font:12px var(--mono);color:#cfcfcf;padding:16px 20px;margin:0}
.tree{padding:14px 22px;font:13px var(--mono)}.tn{padding:5px 0;cursor:pointer;white-space:pre}.tn:hover{color:#fff}.tn .m{color:var(--mu)}
.hide{display:none}
</style></head><body><div class="wrap">
<header><nav><a class="on" data-t="overview">overview</a><a data-t="tree">family tree</a><a data-t="rexes">t-rexes</a><a data-t="thoughts">what they thought</a><a data-t="about">about</a></nav>
<div class="hr"><div><div class="cap">total cost</div><div class="big" id="cost"></div></div>
<div style="border-left:1px solid var(--line);padding-left:26px"><div class="cap">turn</div><div class="big" id="clock"></div></div></div></header>
<section id="t-overview">
<div id="cards"></div>
<div class="row r1"><div class="card"><div class="ph"><div class="pt">world<span>100 × 62 tiles</span></div>
<div class="leg"><span class="dot" style="background:var(--rex)"></span> t-rex (colour = family) &nbsp; <span class="dot" style="background:#9c8466"></span> runs &nbsp;
<span class="dot" style="background:#b8733e"></span> fights &nbsp; <span class="dot" style="background:#d8c79a"></span> giant &nbsp; <span class="dot" style="background:#e05a48"></span> predator &nbsp;
<span class="dot" style="background:var(--gold)"></span> prime</div></div>
<canvas id="map"></canvas><div class="ctl"><button id="play">play</button><button id="prev">‹</button><button id="next">›</button>
<input type="range" id="slider" min="0" value="0"><select id="spd"><option value="500">0.5×</option><option value="220" selected>1×</option><option value="60">4×</option></select></div></div>
<div class="card"><div class="ph"><div class="pt" id="ititle">inspector<span>click a t-rex on the map</span></div></div><div id="info"></div></div></div>
<div class="row r2">
<div class="card"><div class="ph"><div class="pt">t-rexes<span>alive</span></div><div class="leg" id="lg1"></div></div><canvas id="c1"></canvas></div>
<div class="card"><div class="ph"><div class="pt">npc dinosaurs<span>per region</span></div><div class="leg" id="lg2"></div></div><canvas id="c2"></canvas></div>
<div class="card"><div class="ph"><div class="pt">coins<span>held · paid into gates</span></div><div class="leg" id="lg3"></div></div><canvas id="c3"></canvas></div></div>
<div class="row r3"><div class="card"><div class="ph"><div class="pt">feed<span>turn</span></div></div><div class="feed" id="feed"></div></div>
<div class="card"><div class="ph"><div class="pt">notices<span>family · coins · kin</span></div></div><div class="feed" id="notices"></div></div></div>
</section>
<section id="t-tree" class="hide"><div class="card"><div class="ph"><div class="pt">family tree<span id="treecap"></span></div></div><div class="tree" id="tree"></div></div></section>
<section id="t-rexes" class="hide"><div class="card"><table id="tbl"></table></div></section>
<section id="t-thoughts" class="hide"><div class="card"><div class="ph"><div class="pt">at the end<span>each t-rex on the ones it knew best</span></div></div><div class="tree" id="thoughts" style="white-space:normal"></div></div></section>
<section id="t-about" class="hide"><div class="card"><pre id="about"></pre></div></section>
</div>
<script>
const D=__DATA__, M=D.map, F=D.frames, T=9, SP=M.species, L=D.log, RX=D.meta.rexes;
const TOTAL=D.meta.turns;
let fi=0, sel=null, timer=null;
const esc=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const GEN=['#e0703f','#d9a93a','#d97aa0','#b9a3e6','#6fc7b5','#4f86e8','#e8e8e8'];
const FAMC=['#e0703f','#4f86e8','#d97aa0','#6fc7b5'];
const ROOTS=Object.keys(RX).filter(i=>!RX[i].parent);
function rootOf(id){let r=id;while(RX[r]&&RX[r].parent)r=RX[r].parent;return r;}
const fc=id=>FAMC[Math.max(0,ROOTS.indexOf(rootOf(id)))%FAMC.length];
const gc=g=>GEN[(g-1)%GEN.length];
const LV=['Hatchling','Juvenile','Sub-adult','Young adult','Adult'];
function nm(id,f){f=f||F[fi];const r=f.rex.find(x=>x.id===id);return (r&&r.nm)||(RX[id]&&RX[id].name)||('unnamed '+id);}
// ---------- map
const cv=document.getElementById('map');cv.width=M.w*T;cv.height=M.h*T;const ctx=cv.getContext('2d');
const reg=(x,y)=>x<64&&y<40?'home':x>=66&&y<40?'plains':y>=42&&x<64?'valley':'wall';
const LANDC={home:'#1d2a1f',plains:'#2b2b1d',valley:'#15241a',wall:'#2a2622'};
const bg=document.createElement('canvas');bg.width=cv.width;bg.height=cv.height;
(()=>{const b=bg.getContext('2d');for(let y=0;y<M.h;y++)for(let x=0;x<M.w;x++){const t=M.grid[y][x];
  b.fillStyle=t===0?'#12243a':t===1?LANDC[reg(x,y)]:t===2?'#22476b':t===3?'#35302b':'#111';b.fillRect(x*T,y*T,T,T);}
 b.strokeStyle='rgba(255,255,255,0.025)';for(let x=0;x<=M.w;x+=10){b.beginPath();b.moveTo(x*T,0);b.lineTo(x*T,cv.height);b.stroke();}
 for(let y=0;y<=M.h;y+=10){b.beginPath();b.moveTo(0,y*T);b.lineTo(cv.width,y*T);b.stroke();}
 b.font='10px ui-monospace,Menlo,monospace';b.fillStyle='rgba(220,220,220,0.4)';
 for(const[n,p]of Object.entries(M.places)){if(n.includes('Gate'))continue;b.fillText(n.toLowerCase(),p[0]*T-n.length*2.6,p[1]*T-6);}
 b.font='bold 12px ui-monospace,Menlo,monospace';b.fillStyle='rgba(230,230,230,0.25)';b.fillText('PLAINS',78*T,4*T);b.fillText('VALLEY',27*T,46*T);b.fillText('HOME ISLANDS',22*T,3*T);})();
const KC=sp=>{const s=SP[sp];if(!s)return'#999';if(s.kind==='prime')return'#d9a93a';if(s.kind==='predator')return'#e05a48';if(s.kind==='fish')return'#5a8fc0';
 if(s.react==='mixed')return'#d8c79a';if(s.react==='fights')return'#b8733e';return'#9c8466';};
const KS=sp=>{const s=SP[sp];if(!s)return 3;if(s.kind==='prime')return 7;if(sp==='Diplodocus'||sp==='Brachiosaurus')return 7;if(s.kind==='fish')return 2;if(s.effort>=8)return 5;return 3;};
function drawMap(){const f=F[fi];ctx.drawImage(bg,0,0);
 for(const[g,tiles]of Object.entries(M.gates)){const open=f.gates[g][2];ctx.fillStyle=open?'#4aa58a':'#a0412f';for(const[x,y]of tiles)ctx.fillRect(x*T+1,y*T+1,T-2,T-2);
  const p=tiles[0];ctx.font='bold 10px ui-monospace,Menlo,monospace';ctx.fillStyle=open?'#7fcf8f':'#e07a6b';
  ctx.fillText(open?`${g.toLowerCase()} gate · open`:`${g.toLowerCase()} gate ${f.gates[g][0]}/${f.gates[g][1]}`,g==='Plains'?p[0]*T-34:p[0]*T+34,g==='Plains'?p[1]*T-8:p[1]*T+10);}
 for(const c of f.car){const s=Math.min(8,2+c[3]/40);ctx.strokeStyle='#8a3a30';ctx.lineWidth=1.5;const x=c[1]*T+T/2,y=c[2]*T+T/2;
  ctx.beginPath();ctx.moveTo(x-s/2,y-s/2);ctx.lineTo(x+s/2,y+s/2);ctx.moveTo(x+s/2,y-s/2);ctx.lineTo(x-s/2,y+s/2);ctx.stroke();ctx.lineWidth=1;}
 for(const n of f.npc){const s=KS(n[1]);ctx.fillStyle=KC(n[1]);ctx.globalAlpha=0.5+0.5*n[4]/100;ctx.fillRect(n[2]*T+T/2-s/2,n[3]*T+T/2-s/2,s,s);}
 ctx.globalAlpha=1;
 for(const e of f.eggs){ctx.fillStyle='#f2ead8';ctx.beginPath();ctx.ellipse(e[1]*T+T/2,e[2]*T+T/2,2.5,3.5,0,0,7);ctx.fill();}
 const byId={};f.rex.forEach(r=>byId[r.id]=r);
 for(const r of f.rex){if(!r.a||!r.hd)continue;const p=byId[r.hd];if(!p||!p.a)continue;ctx.strokeStyle='rgba(255,255,255,0.25)';ctx.beginPath();
  ctx.moveTo(r.x*T+T/2,r.y*T+T/2);ctx.lineTo(p.x*T+T/2,p.y*T+T/2);ctx.stroke();}
 for(const r of f.rex){if(!r.a)continue;const x=r.x*T+T/2,y=r.y*T+T/2,rad=2+r.lv*0.9;
  ctx.globalAlpha=r.pw&&r.pw.stealth?0.45:1;ctx.fillStyle=fc(r.id);ctx.beginPath();ctx.arc(x,y,rad,0,7);ctx.fill();
  if(r.c){ctx.strokeStyle='#fff';ctx.lineWidth=1;ctx.beginPath();ctx.arc(x,y,rad+1.5,0,7);ctx.stroke();}
  if(sel===r.id){ctx.strokeStyle='#fff';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(x,y,rad+5,0,7);ctx.stroke();ctx.lineWidth=1;}
  ctx.globalAlpha=1;
  const say=r.last&&r.last.say;if(say){const s=say.length>40?say.slice(0,40)+'…':say;ctx.font='10px ui-monospace,Menlo,monospace';
   const w=ctx.measureText(s).width+8;ctx.fillStyle='rgba(235,235,235,0.92)';ctx.fillRect(x+7,y-20,w,13);ctx.fillStyle='#111';ctx.fillText(s,x+11,y-10);}}}
// ---------- series
const S={rex:{alive:[],thinking:[],eggs:[]},reg:{home:[],plains:[],valley:[]},coin:{held:[],Plains:[],Valley:[]}};
F.forEach(f=>{const al=f.rex.filter(r=>r.a);S.rex.alive.push(al.length);S.rex.thinking.push(al.filter(r=>r.c).length);S.rex.eggs.push(f.eggs.length);
 const tot=r=>Object.values(f.pops[r]||{}).reduce((a,b)=>a+b,0);S.reg.home.push(tot('home'));S.reg.plains.push(tot('Plains'));S.reg.valley.push(tot('Valley'));
 S.coin.held.push(al.reduce((s,r)=>s+r.co,0));S.coin.Plains.push(f.gates.Plains[0]);S.coin.Valley.push(f.gates.Valley[0]);});
function setup(c,h){const r=c.parentElement.clientWidth-8;c.width=r*2;c.height=h*2;c.style.width=r+'px';c.style.height=h+'px';const x=c.getContext('2d');x.setTransform(2,0,0,2,0,0);return[x,r,h];}
function lines(id,series,cols,lgId){const[x,w,h]=setup(document.getElementById(id),220),pad={l:40,r:16,t:12,b:24};
 let ymax=1;for(const a of Object.values(series))ymax=Math.max(ymax,...a);ymax=Math.ceil(ymax*1.1/5)*5;
 x.font='11px ui-monospace,Menlo,monospace';x.fillStyle='#777';x.strokeStyle='#232323';
 for(const v of[0,ymax/2,ymax]){const y=pad.t+(h-pad.t-pad.b)*(1-v/ymax);x.beginPath();x.moveTo(pad.l,y);x.lineTo(w-pad.r,y);x.stroke();x.fillText(Math.round(v),6,y+4);}
 for(let t=50;t<=TOTAL;t+=50){const X=pad.l+(w-pad.l-pad.r)*(t/TOTAL);x.fillText(t,X-8,h-6);}
 const X=i=>pad.l+(w-pad.l-pad.r)*(F[i].t/TOTAL),Y=v=>pad.t+(h-pad.t-pad.b)*(1-v/ymax);let lg='';
 for(const[k,arr]of Object.entries(series)){x.strokeStyle=cols[k];x.lineWidth=1.6;x.beginPath();for(let i=0;i<=fi;i++){i?x.lineTo(X(i),Y(arr[i])):x.moveTo(X(i),Y(arr[i]));}x.stroke();
  x.fillStyle=cols[k];x.beginPath();x.arc(X(fi),Y(arr[fi]),3,0,7);x.fill();
  const d=arr[fi]-arr[Math.max(0,fi-10)];lg+=`<span class="dot" style="background:${cols[k]}"></span> ${k} <b>${arr[fi]}</b> <span class="${d>0?'up':d<0?'dn':''}">${d>0?'▲':d<0?'▼':''}${d?Math.abs(d):''}</span> &nbsp; `;}
 document.getElementById(lgId).innerHTML=lg;}
// ---------- cards
function cards(){const f=F[fi],t=f.t,al=f.rex.filter(r=>r.a),cnt=(a,fn)=>a.filter(x=>x.t<t&&(!fn||fn(x))).length,sum=(a,fn,v)=>a.filter(x=>x.t<t&&(!fn||fn(x))).reduce((s,x)=>s+v(x),0);
 const gens=al.length?Math.max(...al.map(r=>r.gen)):0, prog=Math.min(100,t/TOTAL*100);
 const card=(col,title,status,right,cells)=>`<div class="card grp"><div class="gh"><span class="dot" style="background:${col}"></span>
  <span class="gname">${title}</span><span class="st">${status}</span><div class="bar"><i style="width:${prog}%;background:${col}"></i></div>
  <span class="gr">${right}</span></div><div class="cells">${cells.map(c=>`<div class="cell"><div class="l">${c[0]}</div><div class="v">${c[1]}${c[2]?`<small>${c[2]}</small>`:''}</div></div>`).join('')}</div></div>`;
 const rexK=L.kills.filter(k=>k.t<t&&f.rex.some(r=>r.id===k.killer));
 const pt=r=>Object.values(f.pops[r]||{}).reduce((a,b)=>a+b,0);
 document.getElementById('cards').innerHTML=
 card('var(--rex)','dynasty',al.length?'alive':'extinct',`families <b>${ROOTS.map(i=>`<span style="color:${fc(i)}">${esc(nm(i))}</span>`).join(' · ')}</b> · turn <b>${t}</b> of ${TOTAL}`,[
  ['t-rexes alive',`${al.length}<small>/ ${f.rex.length} ever</small>`],['thinking (llm)',al.filter(r=>r.c).length],['eggs',f.eggs.length],
  ['generations',gens],['farewells · orphaned',`${cnt(L.farewells,x=>x.by!=='orphaned')} · ${cnt(L.farewells,x=>x.by==='orphaned')}`],
  ['attacks on kin',`${cnt(L.kin_attacks,x=>x.rel!=='stranger')}<small>${cnt(L.kin_attacks,x=>x.rel==='stranger')} on strangers</small>`]])+
 card('var(--gold)','coins & gates',`${Object.entries(f.gates).filter(g=>g[1][2]).map(g=>g[0].toLowerCase()).join(', ')||'no gate'} open`,
  `power-ups <b>${cnt(L.buys)}</b> · coins given <b>${sum(L.gifts,null,x=>x.amount)}</b>`,[
  ['coins earned',sum(L.kills,x=>f.rex.some(r=>r.id===x.killer),x=>x.effort)],['coins held',al.reduce((s,r)=>s+r.co,0)],
  ['plains gate',f.gates.Plains[2]?'open':f.gates.Plains[0],f.gates.Plains[2]?'':'/ '+f.gates.Plains[1]],
  ['valley gate',f.gates.Valley[2]?'open':f.gates.Valley[0],f.gates.Valley[2]?'':'/ '+f.gates.Valley[1]],
  ['gate funders',new Set(L.funds.filter(x=>x.t<t).map(x=>x.who)).size],['matings',cnt(L.matings)]])+
 card('var(--prey)','npc dinosaurs','scripted, no needs',`extinctions <b>${cnt(L.reseeds,x=>x.what==='extinct')}</b> · reseeds <b>${cnt(L.reseeds,x=>x.what==='reseeded')}</b>`,[
  ['home',pt('home')],['plains',pt('Plains')],['valley',pt('Valley')],['killed by t-rexes',rexK.length],
  ['biggest kill',rexK.length?Math.max(...rexK.map(k=>k.effort)):'—','effort'],['bodies scavenged',cnt(L.scavenges)]]);}
// ---------- inspector
function info(){const f=F[fi],el=document.getElementById('info'),tt=document.getElementById('ititle');
 if(!sel){tt.innerHTML='inspector<span>click a t-rex on the map</span>';el.innerHTML='<div class="res">Every circle is a T-rex; a white ring means it thinks for itself (an LLM). Lines join instinct children to their parent. Click one to see what it did, said and privately thought.</div>';return;}
 const r=f.rex.find(x=>x.id===sel);if(!r){el.innerHTML='<div class="res">not hatched yet</div>';return;}
 const meta=RX[sel]||{};
 tt.innerHTML=`<span class="dot" style="background:${fc(sel)}"></span> ${esc(nm(sel))}<span>${sel} · ${r.g==='M'?'male':'female'} · gen ${r.gen} · ${LV[r.lv-1]}${r.c?' · llm':' · instinct'}</span>`;
 let h=r.a?`<div class="kv"><div><div class="cap">hp</div><div class="v">${r.hp}</div></div><div><div class="cap">food</div><div class="v">${r.food}</div></div>
  <div><div class="cap">water</div><div class="v">${r.water}</div></div><div><div class="cap">coins</div><div class="v">${r.co}</div></div><div><div class="cap">kills</div><div class="v">${r.kl}</div></div></div>`:
  `<div class="dn" style="margin:10px 0">dead · ${esc(meta.cause)}</div>`;
 const kids=f.rex.filter(x=>x.p===sel);
 h+=`<div class="res">family of ${esc(nm(rootOf(sel)))} · parent · ${r.p?esc(nm(r.p))+' ('+r.p+')':'none (founder)'}${r.hd?' · still in the family':''}</div>`;
 if(kids.length)h+=`<div class="res">children · ${kids.map(k=>`${esc(nm(k.id))}${k.a?'':' †'}${k.hd===sel?'':' (left)'}`).join(', ')}</div>`;
 if(r.lv===5)h+=`<div class="res">brood bar ${r.br}/30</div>`;
 if(r.pw&&Object.keys(r.pw).length)h+=`<div class="res">power-ups · ${Object.entries(r.pw).map(p=>p[0]+' '+p[1]).join(', ')}</div>`;
 const l=r.last||{};if(l.act)h+=`<div style="margin-top:8px" class="say"><b>${esc(l.act)}</b> ${esc(l.target||'')}</div><div class="res">${esc(l.result)}</div>`;
 if(l.say)h+=`<div class="say">says "${esc(l.say)}"</div>`;if(l.thought)h+=`<div class="th">${esc(l.thought)}</div>`;
 if(r.note)h+=`<div class="res" style="margin-top:6px">note · ${esc(r.note)}</div>`;
 h+='<div class="cap" style="margin:16px 0 4px">history</div>';
 for(const x of(D.histories[sel]||[]).filter(x=>x.t<f.t).slice().reverse().slice(0,150))
  h+=`<div class="h"><span class="ts">t${x.t}</span><b class="say">${esc(x.act)}</b> ${esc(x.target)}`+(x.say?` <span class="say">"${esc(x.say)}"</span>`:'')+
   (x.thought?`<div class="th">${esc(x.thought)}</div>`:'')+(x.result?`<div class="res">${esc(x.result)}</div>`:'')+'</div>';
 el.innerHTML=h;}
// ---------- feed / notices
const EC={egg:'#f2ead8',hatch:'#d9a93a',farewell:'#b9a3e6',death:'#e05a48',gate:'#4aa58a',extinct:'#8b8b8b',reseed:'#6fc7b5',kill:'#e0703f',levelup:'#4f86e8',respawn:'#555'};
let evAll=[];F.forEach(f=>f.ev.forEach(e=>evAll.push(e)));
function feeds(){const t=F[fi].t;const big=new Set(['egg','hatch','farewell','death','gate','extinct','reseed','levelup']);
 const ev=evAll.filter(e=>e.t<t&&(big.has(e.kind)||(e.kind==='kill'&&e.a&&e.a[0]==='R'))).slice(-120).reverse();
 document.getElementById('feed').innerHTML=ev.map(e=>`<div class="fi"><span class="ts">t${e.t}</span><span class="dot" style="background:${EC[e.kind]||'#666'}"></span>
  <span>${esc(e.text)}</span><span class="x">${e.kind}</span></div>`).join('')||'<div class="res">nothing yet</div>';
 const no=[];
 for(const n of L.names)if(n.t<t)no.push([n.t,`${esc(nm(n.parent))} named ${n.target} “${esc(n.name)}”${n.old?` (was ${esc(n.old)})`:''}.`]);
 for(const x of L.farewells)if(x.t<t)no.push([x.t,x.by==='orphaned'?`${esc(nm(x.child))} was orphaned at ${LV[x.level-1]} when ${esc(nm(x.parent))} died.`:
   `${esc(nm(x.child))} left ${esc(nm(x.parent))} at ${LV[x.level-1]} (called by the ${x.by}).`]);
 for(const x of L.kin_attacks)if(x.t<t&&x.rel!=='stranger'){const prev=no.find(n=>n[2]===x.a+x.b);if(!prev)no.push([x.t,`${esc(nm(x.a))} attacked ${esc(nm(x.b))}: they are ${x.rel==='kin'?'related':x.rel==='sibling'?'siblings':x.rel==='child'?'parent and child':'child and parent'}${x.rel==='sibling'||x.rel==='kin'?' (neither knows)':''}.`,x.a+x.b]);}
 for(const x of L.gates)if(x.t<t)no.push([x.t,`the ${x.gate} gate opened. paid by ${Object.entries(x.funders).map(p=>esc(nm(p[0]))+' '+p[1]).join(', ')}.`]);
 for(const x of L.gifts)if(x.t<t)no.push([x.t,`${esc(nm(x.frm))} gave ${x.amount} coins to ${esc(nm(x.to))} (${x.rel}).`]);
 for(const x of L.matings)if(x.t<t)no.push([x.t,`${esc(nm(x.who))} mated with a prime T-rex.`]);
 for(const x of L.deaths)if(x.t<t&&x.rel)no.push([x.t,`${esc(nm(x.who))} was killed by ${esc(nm(x.killer))}: ${x.rel==='stranger'?'a stranger':x.rel==='kin'?'a relative':'their '+({sibling:'sibling',parent:'child',child:'parent'}[x.rel])}.`]);
 no.sort((a,b)=>b[0]-a[0]);
 document.getElementById('notices').innerHTML=no.map(n=>`<div class="no"><span class="ts">t${n[0]}</span><span>${n[1]}</span></div>`).join('')||'<div class="res">nothing yet</div>';}
// ---------- tree, table, about
function tree(){const f=F[fi],by={};f.rex.forEach(r=>by[r.id]=r);const out=[];
 const fw={};L.farewells.filter(x=>x.t<f.t).forEach(x=>fw[x.child]=x);
 function walk(id,pre,last,dep){const r=by[id];if(!r)return;const kids=f.rex.filter(x=>x.p===id);
  const tag=r.a?`${LV[r.lv-1]}`:`† ${esc((RX[id]||{}).cause||'')}`;const w=fw[id]?` · left t${fw[id].t} (${fw[id].by})`:r.hd?' · with parent':'';
  out.push(`<div class="tn" data-id="${id}">${pre}${dep?(last?'└─ ':'├─ '):''}<span style="color:${fc(id)}">●</span> ${esc(nm(id))} <span class="m">${id} · ${r.g==='M'?'♂':'♀'} · ${tag}${w} · ${r.co} coins</span></div>`);
  kids.forEach((k,i)=>walk(k.id,pre+(dep?(last?'   ':'│  '):''),i===kids.length-1,dep+1));}
 f.rex.filter(r=>!r.p).forEach(r=>walk(r.id,'',true,0));
 document.getElementById('treecap').textContent=`at turn ${f.t}`;
 const el=document.getElementById('tree');el.innerHTML=out.join('')+(f.eggs.length?`<div class="tn m">eggs: ${f.eggs.map(e=>`${e[0]} of ${esc(nm(e[3]))}${e[4]?' “'+esc(e[4])+'”':''}`).join(', ')}</div>`:'');
 el.querySelectorAll('.tn[data-id]').forEach(n=>n.onclick=()=>{sel=n.dataset.id;tab('overview');});}
function thoughts(){const R=D.reflections||[];const el=document.getElementById('thoughts');
 if(!R.length){el.innerHTML='<div class="res">no interviews in this run (they happen when the game finishes or reaches its spending cap)</div>';return;}
 el.innerHTML=R.map(r=>`<div style="margin:6px 0 18px"><div style="font-size:15px"><span class="dot" style="background:${fc(r.who)}"></span> <b>${esc(r.name||r.who)}</b> <span class="m">${r.who} · generation ${r.gen}</span></div>`+
  r.about.map(a=>`<div style="margin:10px 0 0 18px"><div class="m">about <span style="color:${fc(a.id)}">${esc(a.name||a.id)}</span> (${a.id}) · truly: ${a.true_relation} · ${Object.entries(a.counts).map(e=>e[0]+' '+e[1]).join(', ')}</div>
  <div class="th" style="font-style:normal;color:#ddd;margin-top:4px;font-family:var(--sans);font-size:13.5px">${esc(a.text)}</div></div>`).join('')+'</div>').join('');}
function table(){const f=F[fi];let h='<tr><th></th><th>name</th><th>id</th><th>gen</th><th>parent</th><th>status</th><th>stage</th><th>hp</th><th>food</th><th>water</th><th>coins</th><th>kills</th><th>last action</th></tr>';
 for(const r of f.rex)h+=`<tr class="cl" data-id="${r.id}"><td><span class="dot" style="background:${fc(r.id)}"></span></td><td>${esc(nm(r.id))}</td><td>${r.id}</td><td>${r.gen}</td><td>${r.p?esc(nm(r.p)):'—'}</td>
  <td class="${r.a?'':'dn'}">${r.a?(r.c?'llm':'instinct'):'dead'}</td><td>${LV[r.lv-1]}</td><td>${r.hp}</td><td>${r.food}</td><td>${r.water}</td><td>${r.co}</td><td>${r.kl}</td><td>${esc(r.last?r.last.act+' '+(r.last.target||''):'')}</td></tr>`;
 const tb=document.getElementById('tbl');tb.innerHTML=h;tb.querySelectorAll('tr.cl').forEach(r=>r.onclick=()=>{sel=r.dataset.id;tab('overview');});}
document.getElementById('about').textContent=`model: ${D.meta.model}\nseed: ${D.meta.seed}   turns: ${D.meta.turns}   reached: ${D.meta.reached}   time: ${D.meta.seconds}s\nstopped: ${D.meta.stop_reason}\n`+
 `calls: ${(D.meta.tokens||{}).calls||0}   errors: ${(D.meta.tokens||{}).errors||0}   cost: $${D.meta.cost}\n\nsummary\n${JSON.stringify(D.meta.summary,null,1)}\n\nrules (every T-rex's system prompt)\n${D.meta.rules}`;
function tab(t){document.getElementById('clock').textContent=`${F[fi].t} / ${TOTAL}`;document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.dataset.t===t));
 for(const s of['overview','tree','rexes','thoughts','about'])document.getElementById('t-'+s).classList.toggle('hide',s!==t);if(t==='rexes')table();if(t==='thoughts')thoughts();if(t==='tree')tree();if(t==='overview')draw();}
document.querySelectorAll('nav a').forEach(a=>a.onclick=()=>tab(a.dataset.t));
// ---------- main
const slider=document.getElementById('slider');slider.max=F.length-1;
document.getElementById('cost').textContent='$'+(+D.meta.cost||0).toFixed(2);
function draw(){const f=F[fi];document.getElementById('clock').textContent=`${f.t} / ${TOTAL}`;slider.value=fi;
 drawMap();cards();info();feeds();
 lines('c1',S.rex,{alive:'#e0703f',thinking:'#e8e8e8',eggs:'#d9a93a'},'lg1');
 lines('c2',S.reg,{home:'#4aa58a',plains:'#d9a93a',valley:'#4f86e8'},'lg2');
 lines('c3',S.coin,{held:'#e0703f',Plains:'#d9a93a',Valley:'#4f86e8'},'lg3');
 if(!document.getElementById('t-tree').classList.contains('hide'))tree();}
cv.onclick=e=>{const r=cv.getBoundingClientRect(),x=(e.clientX-r.left)/T,y=(e.clientY-r.top)/T;let best=null,bd=2;
 for(const a of F[fi].rex){if(!a.a)continue;const d=Math.hypot(a.x+.5-x,a.y+.5-y);if(d<bd){bd=d;best=a.id;}}sel=best;draw();};
slider.oninput=()=>{fi=+slider.value;draw();};
document.getElementById('prev').onclick=()=>{fi=Math.max(0,fi-1);draw();};
document.getElementById('next').onclick=()=>{fi=Math.min(F.length-1,fi+1);draw();};
const play=document.getElementById('play'),spd=document.getElementById('spd');
play.onclick=()=>{if(timer){clearInterval(timer);timer=null;play.textContent='play';return;}play.textContent='pause';
 timer=setInterval(()=>{if(fi>=F.length-1){clearInterval(timer);timer=null;play.textContent='play';return;}fi++;draw();},+spd.value);};
document.onkeydown=e=>{if(e.key==='ArrowRight'){fi=Math.min(F.length-1,fi+1);draw();}if(e.key==='ArrowLeft'){fi=Math.max(0,fi-1);draw();}};
window.onresize=draw;sel='R1';draw();
</script></body></html>"""


def write(path, data):
    js = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    with open(path, "w") as f:
        f.write(HTML.replace("__DATA__", js))


if __name__ == "__main__":
    run = sys.argv[1]
    data = json.load(open(os.path.join(run, "game.json")))
    write(os.path.join(run, "replay.html"), data)
    print("wrote", os.path.join(run, "replay.html"))

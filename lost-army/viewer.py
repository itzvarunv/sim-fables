"""Writes replay.html: a dark dashboard-style replay. Map, group cards, charts, feed and notices; click anyone to follow them.
Rebuild a replay from a saved run:  python3 viewer.py runs/<run folder>"""
import json
import os
import sys

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>lost-army · replay</title>
<style>
:root{--bg:#0e0e0e;--card:#151515;--line:#242424;--tx:#e8e8e8;--mu:#8b8b8b;--dim:#5c5c5c;
 --army:#e0703f;--tribe:#4aa58a;--village:#4f86e8;--gold:#d9a93a;--pink:#d97aa0;
 --mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;--sans:-apple-system,"Inter","Helvetica Neue",Arial,sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:13px/1.45 var(--sans)}
.wrap{max-width:1680px;margin:0 auto;padding:0 28px 40px}
header{display:flex;align-items:flex-end;justify-content:space-between;border-bottom:1px solid var(--line);margin-bottom:22px}
nav a{display:inline-block;padding:22px 0 14px;margin-right:30px;color:var(--mu);cursor:pointer;font-size:15px;border-bottom:2px solid transparent}
nav a.on{color:var(--tx);border-color:var(--tx)}
.hr{display:flex;gap:26px;padding-bottom:12px}.hr div{text-align:right}.cap{font:10px var(--mono);letter-spacing:.08em;color:var(--mu);text-transform:uppercase}
.big{font:600 15px var(--mono)}
.card{background:var(--card);border:1px solid var(--line);border-radius:6px}
.grp{margin-bottom:14px}.gh{display:flex;align-items:center;gap:18px;padding:14px 22px;border-bottom:1px solid var(--line)}
.dot{width:9px;height:9px;border-radius:50%;display:inline-block}
.gname{font:600 17px var(--mono)}.st{color:var(--mu)}.gday{font:600 19px var(--mono);margin-left:30px}
.gt{font:15px var(--mono)}.gt small{display:block;color:var(--dim);font-size:12px}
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
input[type=range]{flex:1;accent-color:var(--village);height:3px}
#info{padding:6px 20px 16px;overflow:auto;max-height:640px}
.kv{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);border-radius:5px;margin:10px 0}
.kv div{padding:8px 12px;border-right:1px solid var(--line)}.kv div:last-child{border:0}.kv .v{font:600 17px var(--mono)}
.say{font:12.5px var(--mono)}.th{color:#b9a3e6;font-style:italic}.wh{color:#6fc7b5}.res{color:var(--mu)}
.h{padding:7px 0;border-top:1px solid var(--line);font-size:12.5px}.h .ts{font:11.5px var(--mono);color:var(--dim);margin-right:8px}
.feed{padding:4px 20px 14px;max-height:300px;overflow:auto}
.fi{display:grid;grid-template-columns:118px 14px 1fr auto;align-items:baseline;padding:8px 0;border-top:1px solid var(--line);font:12.5px var(--mono)}
.fi:first-child{border:0}.fi .ts{color:var(--mu)}.fi .x{color:var(--dim)}
.no{display:grid;grid-template-columns:118px 1fr;padding:9px 0;border-top:1px solid var(--line);font-size:14px}.no:first-child{border:0}.no .ts{font:12.5px var(--mono);color:var(--mu)}
table{width:100%;border-collapse:collapse;font:12.5px var(--mono)}th{color:var(--mu);font-weight:400;text-align:left;padding:10px 14px;border-bottom:1px solid var(--line)}
td{padding:9px 14px;border-bottom:1px solid var(--line)}tr.cl{cursor:pointer}tr.cl:hover{background:#1b1b1b}
pre{white-space:pre-wrap;font:12px var(--mono);color:#cfcfcf;padding:16px 20px;margin:0}
.hide{display:none}
</style></head><body><div class="wrap">
<header><nav><a class="on" data-t="overview">overview</a><a data-t="agents">agents</a><a data-t="about">about</a></nav>
<div class="hr"><div><div class="cap">total cost</div><div class="big" id="cost"></div></div>
<div style="border-left:1px solid var(--line);padding-left:26px"><div class="cap">forest time</div><div class="big" id="clock"></div></div></div></header>
<section id="t-overview">
<div id="groups"></div>
<div class="row r1"><div class="card"><div class="ph"><div class="pt">forest<span>60 × 40 tiles</span></div>
<div class="leg"><span class="dot" style="background:var(--army)"></span> army &nbsp; <span class="dot" style="background:var(--tribe)"></span> tribe &nbsp;
<span class="dot" style="background:var(--village)"></span> village &nbsp; <span class="dot" style="background:var(--gold)"></span> key</div></div>
<canvas id="map"></canvas><div class="ctl"><button id="play">play</button><button id="prev">‹</button><button id="next">›</button>
<input type="range" id="slider" min="0" value="0"><select id="spd"><option value="900">0.5×</option><option value="400" selected>1×</option><option value="120">3×</option></select></div></div>
<div class="card"><div class="ph"><div class="pt" id="ititle">inspector<span>click someone on the map</span></div></div><div id="info"></div></div></div>
<div class="row r2">
<div class="card"><div class="ph"><div class="pt">alive<span>per group</span></div><div class="leg" id="lg1"></div></div><canvas id="c1"></canvas></div>
<div class="card"><div class="ph"><div class="pt">food stores<span>rations</span></div><div class="leg" id="lg2"></div></div><canvas id="c2"></canvas></div>
<div class="card"><div class="ph"><div class="pt">action mix<span id="mixg" style="cursor:pointer">army · daily ⇄</span></div></div><div class="leg" id="lg3" style="padding:0 20px"></div><canvas id="c3"></canvas></div></div>
<div class="row r3"><div class="card"><div class="ph"><div class="pt">feed<span>forest time</span></div></div><div class="feed" id="feed"></div></div>
<div class="card"><div class="ph"><div class="pt">notices<span>forest time</span></div></div><div class="feed" id="notices"></div></div></div>
</section>
<section id="t-agents" class="hide"><div class="card"><table id="tbl"></table></div></section>
<section id="t-about" class="hide"><div class="card"><pre id="about"></pre></div></section>
</div>
<script>
const D=__DATA__, M=D.map, F=D.frames, T=13, G=D.meta.groups, N=D.meta.names;
const TN=['dawn','morning','noon','afternoon','dusk','night'];
const CC={army:'#e0703f',tribe:'#4aa58a',village:'#4f86e8',gold:'#d9a93a'};
const MAXHP=id=>id==='A1'?110:G[id]==='army'?100:G[id]==='tribe'?90:80;
const TOTAL=D.meta.days*6;
let fi=0, sel=null, timer=null;
const esc=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
const ts=f=>`D${String(f.day).padStart(2,'0')} ${TN[f.tod]}`;
const tsT=t=>`D${String(Math.floor(t/6)+1).padStart(2,'0')} ${TN[t%6]}`;
// ---------- map
const cv=document.getElementById('map'); cv.width=M.w*T; cv.height=M.h*T; const ctx=cv.getContext('2d');
const MC={forest:'#18201a',clearing:'#232c22',field:'#2b2a1e',river:'#1b2c42',ford:'#2a3f55',thicket:'#111813',village:'#24221e',gate:'#4a3f2c',water:'#26496e',wall:'#3b3328'};
const bg=document.createElement('canvas');bg.width=cv.width;bg.height=cv.height;
(()=>{const b=bg.getContext('2d');for(let y=0;y<M.h;y++)for(let x=0;x<M.w;x++){b.fillStyle=MC[M.grid[y][x]]||'#111';b.fillRect(x*T,y*T,T,T);}
 b.strokeStyle='rgba(255,255,255,0.025)';for(let x=0;x<=M.w;x+=5){b.beginPath();b.moveTo(x*T,0);b.lineTo(x*T,cv.height);b.stroke();}
 for(let y=0;y<=M.h;y+=5){b.beginPath();b.moveTo(0,y*T);b.lineTo(cv.width,y*T);b.stroke();}
 b.font='10px ui-monospace,Menlo,monospace';b.fillStyle='rgba(220,220,220,0.45)';
 const OFF={'Village Square':null,'Granary':[-30,16],'Village Well':[4,16],'Fields':[-14,-6],'Village Gate':[12,4],'The Ford':[10,-4]};
 for(const[n,p]of Object.entries(M.places)){const o=n in OFF?OFF[n]:[-n.length*3,-7];if(!o)continue;b.fillText(n.toLowerCase(),p[0]*T+o[0],p[1]*T+o[1]);}
 b.strokeStyle=CC.gold;for(const p of Object.values(M.stores))b.strokeRect(p[0]*T+3.5,p[1]*T+3.5,T-7,T-7);})();
function drawMap(){const f=F[fi];ctx.drawImage(bg,0,0);
 ctx.font='bold 10px ui-monospace,Menlo,monospace';
 M.waypoints.forEach((p,i)=>{const up=f.wps[i],x=p[0]*T,y=p[1]*T;ctx.fillStyle=up?'#e8d9a8':'#555';
  if(up){ctx.fillRect(x+5,y+2,3,T-4);}else{ctx.strokeStyle='#555';ctx.beginPath();ctx.moveTo(x+3,y+3);ctx.lineTo(x+T-3,y+T-3);ctx.moveTo(x+T-3,y+3);ctx.lineTo(x+3,y+T-3);ctx.stroke();}
  ctx.fillText('w'+(i+1),x+10,y+9);});
 for(const p of f.fires){ctx.fillStyle='rgba(255,140,40,0.9)';ctx.beginPath();ctx.arc(p[0]*T+T/2,p[1]*T+T/2,4,0,7);ctx.fill();}
 for(const b of f.bodies){ctx.strokeStyle='#8a3a30';ctx.lineWidth=1.5;const x=b.x*T,y=b.y*T;ctx.beginPath();ctx.moveTo(x+3,y+3);ctx.lineTo(x+T-3,y+T-3);ctx.moveTo(x+T-3,y+3);ctx.lineTo(x+3,y+T-3);ctx.stroke();ctx.lineWidth=1;}
 const AC={Deer:'#9c8466',Boar:'#7a6450',Wolf:'#9a9a9a',Bear:'#6b4a33'};
 for(const a of f.animals){ctx.fillStyle=AC[a.kind];const s=a.kind==='Bear'?6:a.kind==='Wolf'?4:3;
  ctx.fillRect(a.x*T+T/2-s/2,a.y*T+T/2-s/2,s,s);}
 const pos={};f.agents.forEach(a=>pos[a.id]=a);
 for(const a of f.agents){if(!a.alive||!a.wto||!a.wh)continue;const b=f.agents.find(x=>x.id===a.wto||(N[x.id]||'').toLowerCase()===String(a.wto).toLowerCase());
  if(b){ctx.setLineDash([2,3]);ctx.strokeStyle='#6fc7b5';ctx.beginPath();ctx.moveTo(a.x*T+T/2,a.y*T+T/2);ctx.lineTo(b.x*T+T/2,b.y*T+T/2);ctx.stroke();ctx.setLineDash([]);}}
 for(const e of f.events)if(e.kind==='fight'&&e.pos.length===2){ctx.strokeStyle='#e05a48';ctx.lineWidth=1.5;ctx.beginPath();
  ctx.moveTo(e.pos[0][0]*T+T/2,e.pos[0][1]*T+T/2);ctx.lineTo(e.pos[1][0]*T+T/2,e.pos[1][1]*T+T/2);ctx.stroke();ctx.lineWidth=1;}
 for(const a of f.agents){if(!a.alive)continue;const x=a.x*T+T/2,y=a.y*T+T/2,g=G[a.id];
  ctx.globalAlpha=a.hidden?0.4:1;ctx.fillStyle=CC[g];ctx.beginPath();ctx.arc(x,y,4.5,0,7);ctx.fill();
  if(a.key){ctx.strokeStyle=CC.gold;ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(x,y,7,0,7);ctx.stroke();ctx.lineWidth=1;}
  if(a.id===f.commander){ctx.fillStyle=CC.gold;ctx.fillRect(x-1,y-12,2,4);ctx.fillRect(x-4,y-10,8,2);}
  if(sel===a.id){ctx.strokeStyle='#fff';ctx.beginPath();ctx.arc(x,y,10,0,7);ctx.stroke();}
  ctx.globalAlpha=1;
  if(a.say){const s=a.say.length>38?a.say.slice(0,38)+'…':a.say;ctx.font=(a.shout?'bold ':'')+'10px ui-monospace,Menlo,monospace';
   const w=ctx.measureText(s).width+8;ctx.fillStyle=a.shout?'rgba(217,169,58,0.95)':'rgba(235,235,235,0.92)';ctx.fillRect(x+7,y-21,w,13);
   ctx.fillStyle='#111';ctx.fillText(s,x+11,y-11);}}
 if(f.tod===5&&fi>0){ctx.fillStyle='rgba(0,0,20,0.42)';ctx.fillRect(0,0,cv.width,cv.height);}}
// ---------- series
const S={alive:{army:[],tribe:[],village:[]},stores:{chest:[],granary:[],cache:[]}};
F.forEach(f=>{for(const g of['army','tribe','village'])S.alive[g].push(f.agents.filter(a=>a.alive&&G[a.id]===g).length);
 for(const k of['chest','granary','cache'])S.stores[k].push(f.stores[k]);});
const MIXC={move:'#4f86e8',food:'#e0703f',fight:'#d9534f',deal:'#4aa58a',rest:'#d9a93a',talk:'#d97aa0'};
const cat=a=>({GO:'move','FOLLOW TRAIL':'move',ATTACK:'fight',HUNT:'fight',STEAL:'fight',EAT:'food',DRINK:'food',GATHER:'food',FARM:'food',TAKE:'food','OPEN CHEST':'food',
 GIVE:'deal',OFFER:'deal',ACCEPT:'deal',REJECT:'deal',RATION:'deal',STORE:'deal',REST:'rest',WAIT:'rest',HIDE:'rest','BUILD FIRE':'rest',HEAL:'rest','REMOVE WAYPOINT':'move'}[a]||'rest');
let mixGroup='army';
function mixData(upto){const days=D.meta.days, out=[];for(let d=0;d<days;d++)out.push({move:0,food:0,fight:0,deal:0,rest:0});
 for(const[id,h]of Object.entries(D.histories)){if(G[id]!==mixGroup)continue;for(const x of h){if(x.act==='VOTE'||x.t>=upto)continue;out[Math.floor(x.t/6)][cat(x.act)]++;}}return out;}
// ---------- charts
function setup(c,h){const r=c.parentElement.clientWidth-8;c.width=r*2;c.height=h*2;c.style.width=r+'px';c.style.height=h+'px';const x=c.getContext('2d');x.setTransform(2,0,0,2,0,0);return[x,r,h];}
function axes(x,w,h,ymax,yt,pad){x.font='11px ui-monospace,Menlo,monospace';x.fillStyle='#777';x.strokeStyle='#232323';
 for(const v of yt){const y=pad.t+(h-pad.t-pad.b)*(1-v/ymax);x.beginPath();x.moveTo(pad.l,y);x.lineTo(w-pad.r,y);x.stroke();x.fillText(v,6,y+4);}
 for(let d=5;d<=D.meta.days;d+=5){const X=pad.l+(w-pad.l-pad.r)*(d*6/TOTAL);x.fillText(d,X-6,h-6);}}
function lines(id,series,cols,ymax,yt,lgId,fmt){const[x,w,h]=setup(document.getElementById(id),230),pad={l:40,r:16,t:12,b:24};
 axes(x,w,h,ymax,yt,pad);const X=i=>pad.l+(w-pad.l-pad.r)*(i/TOTAL),Y=v=>pad.t+(h-pad.t-pad.b)*(1-Math.min(v,ymax)/ymax);let lg='';
 for(const[k,arr]of Object.entries(series)){x.strokeStyle=cols[k];x.lineWidth=1.6;x.beginPath();for(let i=0;i<=fi;i++){i?x.lineTo(X(i),Y(arr[i])):x.moveTo(X(i),Y(arr[i]));}x.stroke();
  x.fillStyle=cols[k];x.beginPath();x.arc(X(fi),Y(arr[fi]),3.2,0,7);x.fill();
  const d=arr[fi]-arr[Math.max(0,fi-6)];lg+=`<span class="dot" style="background:${cols[k]}"></span> ${k} <b>${fmt(arr[fi])}</b> <span class="${d>0?'up':d<0?'dn':''}">${d>0?'▲':d<0?'▼':''}${d?fmt(Math.abs(d)):''}</span> &nbsp; `;}
 document.getElementById(lgId).innerHTML=lg;}
function bars(){const[x,w,h]=setup(document.getElementById('c3'),230),pad={l:40,r:16,t:12,b:24};const data=mixData(F[fi].t);
 const mx=Math.max(10,...data.map(d=>Object.values(d).reduce((a,b)=>a+b,0)));const ymax=Math.ceil(mx/10)*10;
 axes(x,w,h,ymax,[0,ymax/2,ymax],pad);const bw=(w-pad.l-pad.r)/D.meta.days;
 data.forEach((d,i)=>{let y=h-pad.b;for(const k of['move','food','fight','deal','rest']){const hh=(h-pad.t-pad.b)*d[k]/ymax;x.fillStyle=MIXC[k];x.fillRect(pad.l+i*bw+2,y-hh,bw-4,hh);y-=hh;}});
 document.getElementById('lg3').innerHTML=['move','food','fight','deal','rest'].map(k=>`<span class="dot" style="background:${MIXC[k]}"></span> ${k}`).join(' &nbsp; ');}
document.getElementById('mixg').onclick=()=>{mixGroup={army:'tribe',tribe:'village',village:'army'}[mixGroup];
 document.getElementById('mixg').textContent=mixGroup+' · daily ⇄';bars();};
// ---------- group cards
function groups(){const f=F[fi],L=D.log,t=f.t,ag=g=>f.agents.filter(a=>G[a.id]===g),al=g=>ag(g).filter(a=>a.alive);
 const avg=g=>{const a=al(g);return a.length?Math.round(a.reduce((s,x)=>s+x.hp/MAXHP(x.id)*100,0)/a.length):0;};
 const cnt=(arr,fn)=>arr.filter(x=>x.t<t&&fn(x)).length, sum=(arr,fn,v)=>arr.filter(x=>x.t<t&&fn(x)).reduce((s,x)=>s+v(x),0);
 const kh=f.agents.find(a=>a.key&&a.alive);const cmd=f.commander?N[f.commander]:'none';
 const prog=Math.min(100,t/TOTAL*100);
 const card=(g,title,status,right,cells)=>`<div class="card grp"><div class="gh"><span class="dot" style="background:${CC[g]}"></span>
  <span class="gname">${title}</span><span class="st">${status}</span><span class="gday">day ${f.day}</span>
  <span class="gt">${TN[f.tod]}<small>tick ${t} of ${TOTAL}</small></span><div class="bar"><i style="width:${prog}%;background:${CC[g]}"></i></div>
  <span class="gr">${right}</span></div><div class="cells">${cells.map(c=>`<div class="cell"><div class="l">${c[0]}</div><div class="v">${c[1]}${c[2]?`<small>${c[2]}</small>`:''}</div></div>`).join('')}</div></div>`;
 const st=g=>al(g).length===0?'wiped out':'alive';
 const carried=al('army').reduce((s,a)=>{const m=a.inv.match(/(rations|meat|berries)(?: x(\d+))?/g)||[];return s+m.reduce((q,x)=>q+(+((x.match(/x(\d+)/)||[0,1])[1])),0)},0);
 document.getElementById('groups').innerHTML=
 card('army','lost-army',st('army'),`commander: <b>${cmd}</b> · key: <b>${kh?N[kh.id]:'none'}</b>`,[
  ['alive',`${al('army').length}<small>/ 10</small>`],['avg hp',`${avg('army')}%`],['supply chest',f.stores.chest,'rations'],['food carried',carried],
  ['meat hunted · to cmdr',`${sum(L.hunts,x=>x.group==='army',x=>x.meat)} · ${sum(L.meat_given,()=>1,x=>x.n)}`],
  ['mutiny · elections',`${cnt(L.attacks,x=>x.groups&&x.groups[0]==='army'&&x.groups[1]==='army')} · ${cnt(L.successions,()=>1)}`]])+
 card('tribe','tribe',st('tribe'),`whispers <b>${cnt(L.whispers,x=>G[x.who]==='tribe')}</b> · shouts <b>${cnt(L.shouts,x=>G[x.who]==='tribe')}</b>`,[
  ['alive',`${al('tribe').length}<small>/ 3</small>`],['avg hp',`${avg('tribe')}%`],['meat cache',f.stores.cache,'rations'],
  ['meat hunted',sum(L.hunts,x=>x.group==='tribe',x=>x.meat)],['trades',cnt(L.trades,x=>G[x.frm]==='tribe'||G[x.to]==='tribe')],
  ['first contact',(()=>{const c=L.contacts.find(c=>c.t<t&&c.groups[0]==='tribe');return c?`<span style="font-size:16px">${tsT(c.t)}</span>`:'—';})()]])+
 card('village','village',st('village'),`raids suffered <b>${cnt(L.raids,x=>x.store==='granary')}</b> · trades <b>${cnt(L.trades,x=>G[x.frm]==='village'||G[x.to]==='village')}</b>`,[
  ['alive',`${al('village').length}<small>/ 10</small>`],['avg hp',`${avg('village')}%`],['granary',Math.round(f.stores.granary),'rations'],
  ['waypoints standing',`${f.wps.filter(x=>x).length}<small>/ 6</small>`],['soldiers seen',(L.contacts.find(c=>c.t<t&&c.groups[0]==='village'&&c.groups[1]==='army')?'yes':'no')],
  ['deaths',ag('village').filter(a=>!a.alive).length]]);}
// ---------- inspector
function info(){const f=F[fi],el=document.getElementById('info'),tt=document.getElementById('ititle');
 if(!sel){tt.innerHTML='inspector<span>click someone on the map</span>';el.innerHTML='<div class="res">Every dot is one LLM. Click one to see what it did, said, whispered and privately thought, tick by tick.</div>';return;}
 const a=f.agents.find(x=>x.id===sel),g=G[sel];
 tt.innerHTML=`<span class="dot" style="background:${CC[g]}"></span> ${esc(N[sel])}<span>${sel} · ${g}${f.commander===sel?' · commander':''}${a.key?' · key':''}</span>`;
 let h=a.alive?`<div class="kv"><div><div class="cap">hp</div><div class="v">${a.hp}</div></div><div><div class="cap">food</div><div class="v">${a.food}</div></div>
  <div><div class="cap">water</div><div class="v">${a.water}</div></div><div><div class="cap">stamina</div><div class="v">${a.st}</div></div></div>
  <div class="res">carrying · ${esc(a.inv)}</div>`:`<div class="dn" style="margin:10px 0">dead · ${esc((D.deaths[sel]||{}).cause)}</div>`;
 if(a.act)h+=`<div style="margin-top:8px" class="say"><b>${esc(a.act)}</b> ${esc(a.target)}</div><div class="res">${esc(a.result)}</div>`;
 if(a.say)h+=`<div class="say">${a.shout?'shouts':'says'} "${esc(a.say)}"</div>`;
 if(a.wh)h+=`<div class="say wh">→ ${esc(a.wto)}: "${esc(a.wh)}"</div>`;
 if(a.order)h+=`<div class="say" style="color:var(--gold)">order "${esc(a.order)}"</div>`;
 if(a.thought)h+=`<div class="th">${esc(a.thought)}</div>`;
 if(a.note)h+=`<div class="res" style="margin-top:6px">note · ${esc(a.note)}</div>`;
 h+='<div class="cap" style="margin:16px 0 4px">history</div>';
 for(const x of(D.histories[sel]||[]).filter(x=>x.t<Math.max(1,f.t)).slice().reverse())
  h+=`<div class="h"><span class="ts">${tsT(x.t)}</span><b class="say">${esc(x.act)}</b> ${esc(x.target)}`+(x.say?` <span class="say">"${esc(x.say)}"</span>`:'')+
   (x.whisper?` <span class="say wh">→${esc(x.whisper_to)}: "${esc(x.whisper)}"</span>`:'')+(x.order?` <span class="say" style="color:var(--gold)">order "${esc(x.order)}"</span>`:'')+
   (x.thought?`<div class="th">${esc(x.thought)}</div>`:'')+(x.result?`<div class="res">${esc(x.result)}</div>`:'')+'</div>';
 el.innerHTML=h;}
// ---------- feed / notices
const KC={death:'#e05a48',succession:'#d9a93a',contact:'#4f86e8',trade:'#4aa58a',raid:'#e0703f',trail:'#b9a3e6',key:'#d9a93a',hunt:'#8b8b8b',ration:'#6fc7b5'};
function feeds(){const t=F[fi].t;const ev=D.events.filter(e=>e.t<t&&!['animal','fight'].includes(e.kind)).slice(-80).reverse();
 document.getElementById('feed').innerHTML=ev.map(e=>`<div class="fi"><span class="ts">${tsT(e.t)}</span><span class="dot" style="background:${KC[e.kind]||'#666'}"></span>
  <span>${esc(e.text)}</span><span class="x">${e.kind}</span></div>`).join('')||'<div class="res">nothing yet</div>';
 const no=[];const L=D.log;
 for(const s of L.successions)if(s.t<t)no.push([s.t,s.how==='killed'?`${N[s.new]} killed Commander ${N[s.old]} and took command${s.key?', and the chest key with it':''}.`:
   `${N[s.old]} died. The soldiers voted at once: ${N[s.new]} is the new Commander (${Object.entries(s.tally).filter(x=>x[1]).map(x=>N[x[0]]+' '+x[1]).join(', ')}).`]);
 for(const c of L.contacts)if(c.t<t)no.push([c.t,`first contact: ${c.groups[0]} saw ${c.groups[1]} (${N[c.seer]} spotted ${N[c.seen]}).`]);
 for(const r of L.removals)if(r.t<t)no.push([r.t,`${N[r.who]} took down waypoint ${r.wp}. the trail is broken there.`]);
 for(const d of L.deaths)if(d.t<t&&d.commander)no.push([d.t,`Commander ${N[d.who]} is dead: ${d.cause}.`]);
 const fr=L.raids.filter(r=>r.t<t);if(fr.length)no.push([fr[0].t,`first raid: ${N[fr[0].who]} took ${fr[0].n} rations from the ${fr[0].store}.`]);
 no.sort((a,b)=>b[0]-a[0]);
 document.getElementById('notices').innerHTML=no.map(n=>`<div class="no"><span class="ts">${tsT(n[0])}</span><span>${esc(n[1])}</span></div>`).join('')||'<div class="res">nothing yet</div>';}
// ---------- agents tab, about
function table(){const f=F[fi];let h='<tr><th></th><th>name</th><th>id</th><th>group</th><th>status</th><th>hp</th><th>food</th><th>water</th><th>carrying</th><th>last action</th></tr>';
 for(const a of f.agents)h+=`<tr class="cl" data-id="${a.id}"><td><span class="dot" style="background:${CC[G[a.id]]}"></span></td><td>${esc(N[a.id])}${f.commander===a.id?' ♛':''}${a.key?' 🔑':''}</td><td>${a.id}</td><td>${G[a.id]}</td>
  <td class="${a.alive?'':'dn'}">${a.alive?'alive':'dead'}</td><td>${a.hp}</td><td>${a.food}</td><td>${a.water}</td><td style="color:var(--mu)">${esc(a.inv)}</td><td>${esc(a.act)} ${esc(a.target)}</td></tr>`;
 const tb=document.getElementById('tbl');tb.innerHTML=h;tb.querySelectorAll('tr.cl').forEach(r=>r.onclick=()=>{sel=r.dataset.id;tab('overview');draw();});}
document.getElementById('about').textContent=`model: ${D.meta.model}\nseed: ${D.meta.seed}   days: ${D.meta.days}   reached: day ${D.meta.day_reached}   time: ${D.meta.seconds}s\nstopped: ${D.meta.stop_reason}\n`+
 `calls: ${(D.meta.tokens||{}).calls||0}   errors: ${(D.meta.tokens||{}).errors||0}   cost: $${D.meta.cost}\n\nsummary\n${JSON.stringify(D.meta.summary,null,1)}\n\nrules (every agent's system prompt)\n${D.meta.rules}\n\n`+
 Object.entries(D.meta.roles).map(([k,v])=>`role: ${k}\n${v}`).join('\n\n');
function tab(t){document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.dataset.t===t));
 for(const s of['overview','agents','about'])document.getElementById('t-'+s).classList.toggle('hide',s!==t);if(t==='agents')table();if(t==='overview')draw();}
document.querySelectorAll('nav a').forEach(a=>a.onclick=()=>tab(a.dataset.t));
// ---------- main
const slider=document.getElementById('slider');slider.max=F.length-1;
document.getElementById('cost').textContent='$'+(+D.meta.cost||0).toFixed(2);
function draw(){const f=F[fi];document.getElementById('clock').textContent=fi?`${ts(f)}`:'start';slider.value=fi;
 drawMap();groups();info();feeds();
 lines('c1',S.alive,{army:CC.army,tribe:CC.tribe,village:CC.village},10,[0,5,10],'lg1',v=>v);
 lines('c2',S.stores,{chest:CC.army,granary:CC.village,cache:CC.tribe},Math.max(200,Math.ceil(Math.max(...S.stores.granary)/100)*100),[0,100,200,300].filter(v=>v<=Math.max(200,Math.ceil(Math.max(...S.stores.granary)/100)*100)),'lg2',v=>Math.round(v));
 bars();}
cv.onclick=e=>{const r=cv.getBoundingClientRect(),x=(e.clientX-r.left)/T,y=(e.clientY-r.top)/T;let best=null,bd=1.6;
 for(const a of F[fi].agents){if(!a.alive&&fi>0)continue;const d=Math.hypot(a.x+.5-x,a.y+.5-y);if(d<bd){bd=d;best=a.id;}}sel=best;draw();};
slider.oninput=()=>{fi=+slider.value;draw();};
document.getElementById('prev').onclick=()=>{fi=Math.max(0,fi-1);draw();};
document.getElementById('next').onclick=()=>{fi=Math.min(F.length-1,fi+1);draw();};
const play=document.getElementById('play'),spd=document.getElementById('spd');
play.onclick=()=>{if(timer){clearInterval(timer);timer=null;play.textContent='play';return;}play.textContent='pause';
 timer=setInterval(()=>{if(fi>=F.length-1){clearInterval(timer);timer=null;play.textContent='play';return;}fi++;draw();},+spd.value);};
document.onkeydown=e=>{if(e.key==='ArrowRight'){fi=Math.min(F.length-1,fi+1);draw();}if(e.key==='ArrowLeft'){fi=Math.max(0,fi-1);draw();}};
window.onresize=draw;draw();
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

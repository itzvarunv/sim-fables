"""Writes a self-contained replay page for one game (open it in any browser)."""
import json

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Dino Isles replay</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#050607;color:#d8dde2;font:13px/1.4 ui-monospace,Menlo,Consolas,monospace}
header{display:flex;gap:16px;align-items:baseline;padding:10px 16px;border-bottom:1px solid #1b2228}
h1{font-size:16px;margin:0;color:#39ff88;letter-spacing:.12em}.sub{color:#6b7782}
main{display:flex;gap:14px;padding:14px;align-items:flex-start}canvas{display:block;border:1px solid #1b2228;cursor:pointer}
#ctrl{display:flex;gap:10px;align-items:center;margin-top:8px}button,select{background:#0e1317;color:#d8dde2;border:1px solid #2a343c;padding:4px 10px;font:inherit;cursor:pointer}
button:hover{border-color:#39ff88}input[type=range]{flex:1;accent-color:#39ff88}#tick{min-width:100px;color:#39ff88}
#side{flex:1;min-width:430px;display:flex;flex-direction:column;gap:12px}.card{border:1px solid #1b2228;padding:10px 12px;background:#080b0d}
.card h2{font-size:11px;margin:0 0 8px;color:#6b7782;letter-spacing:.12em;text-transform:uppercase}
.bar{height:6px;background:#141a1f;margin:2px 0 6px}.bar i{display:block;height:100%}
.row{display:flex;justify-content:space-between;gap:8px}.muted{color:#6b7782}.say{color:#ffe14d}
#feed,#hist{max-height:210px;overflow:auto;font-size:12px}#feed div,#hist div{padding:2px 0;border-bottom:1px solid #10161a;cursor:pointer}
.kill{color:#ff3b5c}.bite{color:#ff8a65}.defend{color:#39ff88}.bees{color:#ffd000}.lvl{color:#00e5ff}.betray{color:#ff4df0}
.stat{display:inline-block;margin:0 14px 4px 0}.stat b{color:#fff;font-size:15px}
#roster{display:grid;grid-template-columns:repeat(2,1fr);gap:1px 8px;font-size:12px;max-height:300px;overflow:auto}#roster span{white-space:nowrap}
#roster div{cursor:pointer;padding:1px 4px;display:flex;align-items:center;gap:6px}#roster div:hover,#roster .on{background:#11191e}
#roster canvas{border:none;flex:none}.dead{opacity:.4}
</style></head><body>
<header><h1>DINO ISLES</h1><span class="sub" id="metaline"></span></header>
<main><div><canvas id="map"></canvas>
<div id="ctrl"><button id="play">Play</button><input type="range" id="slider" min="0" value="0"><span id="tick"></span>
<label class="muted"><input type="checkbox" id="names" checked> names</label><select id="speed"><option value="700">slow</option><option value="300" selected>normal</option><option value="90">fast</option></select></div>
<div class="card" style="margin-top:10px"><h2>Whole game</h2><div id="stats"></div></div></div>
<div id="side"><div class="card"><h2>Players · # = Asset number · L = level · kills/deaths</h2><div id="roster"></div></div>
<div class="card"><h2>Selected</h2><div id="info" class="muted">Click a player on the map or in the list.</div></div>
<div class="card"><h2>Its turns</h2><div id="hist" class="muted">-</div></div>
<div class="card"><h2>This turn</h2><div id="feed"></div></div></div></main>
<script>
const META=__META__,TER=__TER__,NEST=__NEST__,F=__FRAMES__;
const C=15,W=TER[0].length,H=TER.length;
const COL={"T-rex":"#ff3b5c","Spinosaurus":"#00e5ff","Triceratops":"#a6ff00","Stegosaurus":"#ffae00","Velociraptor":"#ff7ad9","Ankylosaurus":"#c77dff",
 "Compy":"#8c969e","Gallimimus":"#b3bcc3","Parasaurolophus":"#d8c48a","Iguanodon":"#9fb59a","Fish":"#4fc3ff","Diplocaulus":"#6fe3a5"};
const LV=["Hatchling","Juvenile","Sub-adult","Young adult","Adult"],NEED=[0,40,100,180,280];
// ---- species head icons, drawn facing right in a -1..1 box ----
const HEAD={
 "T-rex":g=>{poly(g,[[-.95,-.35],[-.3,-.7],[.55,-.6],[.95,-.3],[.95,-.05],[.25,0],[.9,.2],[.85,.45],[-.2,.55],[-.95,.35]]);eye(g,.15,-.35);teeth(g,[[.3,0],[.5,0],[.7,0]])},
 "Spinosaurus":g=>{poly(g,[[-.9,-.15],[-.75,-.9],[-.45,-.98],[-.2,-.75],[-.15,-.25],[.95,-.05],[.95,.12],[-.1,.25],[-.9,.4]]);eye(g,-.3,-.1);
   g.strokeStyle='rgba(0,0,0,.45)';g.lineWidth=.08;for(const x of [-.7,-.55,-.4]){g.beginPath();g.moveTo(x,-.2);g.lineTo(x,-.85);g.stroke()}},
 "Triceratops":g=>{poly(g,[[-.95,-.95],[-.35,-.75],[-.1,-.2],[.6,-.15],[.95,.15],[.6,.45],[-.2,.5],[-.95,.6]]);
   g.fillStyle='#f4f1e6';poly(g,[[.05,-.25],[.75,-.85],[.2,-.15]],1);poly(g,[[.6,-.12],[.95,-.45],[.75,-.05]],1);eye(g,.1,0)},
 "Stegosaurus":g=>{poly(g,[[-.95,0],[-.3,-.25],[.5,-.2],[.95,.05],[.55,.3],[-.4,.35],[-.95,.4]]);
   for(const [x,h] of [[-.85,.55],[-.55,.7],[-.25,.5]])poly(g,[[x-.17,-.08],[x,-.08-h],[x+.17,-.1]]);eye(g,.35,-.02)},
 "Velociraptor":g=>{poly(g,[[-.9,-.2],[-.2,-.45],[.95,-.15],[.95,.05],[-.1,.25],[-.9,.3]]);eye(g,-.1,-.18);poly(g,[[-.9,-.2],[-.95,-.7],[-.55,-.35]])},
 "Ankylosaurus":g=>{poly(g,[[-.95,-.45],[.5,-.5],[.95,-.1],[.95,.2],[.5,.45],[-.95,.5]]);g.fillStyle='rgba(0,0,0,.3)';
   for(const x of [-.6,-.2,.2])poly(g,[[x-.15,-.45],[x,-.75],[x+.15,-.45]],1);eye(g,.45,-.15)},
};
function poly(g,p,keep){g.beginPath();g.moveTo(p[0][0],p[0][1]);for(const q of p.slice(1))g.lineTo(q[0],q[1]);g.closePath();g.fill()}
function eye(g,x,y){g.fillStyle='#050607';g.beginPath();g.arc(x,y,.11,0,7);g.fill()}
function teeth(g,pts){g.fillStyle='#fff';for(const [x,y] of pts)poly(g,[[x-.06,y],[x,y+.14],[x+.06,y]])}
function head(g,sp,x,y,r,dead){g.save();g.translate(x,y);g.scale(r,r);g.fillStyle=dead?'#444':COL[sp];HEAD[sp](g);g.restore()}
// ---- map ----
const cv=document.getElementById('map'),g=cv.getContext('2d');cv.width=W*C;cv.height=H*C;
const sl=document.getElementById('slider');sl.max=F.length-1;let cur=0,sel=null,timer=null,showNames=true;document.getElementById('names').onchange=e=>{showNames=e.target.checked;draw()};
document.getElementById('metaline').textContent=`brain: ${META.model} · seed ${META.seed} · ${META.turns} turns`+(META.cost?` · cost $${META.cost}`:'');
const S=META.stats;document.getElementById('stats').innerHTML=[["kills",S.kills],["starved",S.starved],["stung to death",S.stung_to_death],["left nursery",S.left_nursery],["nursery kills",S.nursery_kills],["bites",S.bites],["gang-ups",S.gang_ups],["3rd-party ambushes",S.third_party],["defended others",S.defended_others],["foolish deaths",S.foolish_deaths],["bit wild adults",S.apex_bitten_by_players],["wild adults killed",S.apex_killed_by_players],["killed by wild adults",S.players_killed_by_apex],["truce talk",S.truce_talk],["broken truces",S.broken_truces],["things said",S.says]].map(([k,v])=>`<span class="stat"><b>${v}</b> ${k}</span>`).join('');
const bg=document.createElement('canvas');bg.width=cv.width;bg.height=cv.height;const b=bg.getContext('2d');
for(let y=0;y<H;y++)for(let x=0;x<W;x++){const t=TER[y][x];b.fillStyle=t==0?'#06111b':t==1?(NEST[y][x]?'#1a2414':'#0d1a12'):t==2?'#0f4b63':t==3?'#2b2622':'#4a3a26';b.fillRect(x*C,y*C,C,C);
 if(t==1&&((x*7+y*13)%9==0)){b.fillStyle=NEST[y][x]?'#2f4a1f':'#173322';b.fillRect(x*C+6,y*C+6,3,3)}
 if(t==3){b.fillStyle='#3a332c';b.fillRect(x*C+2,y*C+2,C-4,C-4)}}
b.fillStyle='#ffd000';b.font='10px monospace';
{let sx=0,sy=0,n=0;for(let y=0;y<H;y++)for(let x=0;x<W;x++)if(NEST[y][x]){sx+=x;sy+=y;n++}b.fillText('NURSERY',(sx/n-3)*C,(sy/n-4.6)*C)}
function draw(){const f=F[cur];g.drawImage(bg,0,0);
 for(const c of f.c){g.strokeStyle=`rgba(210,140,90,${Math.max(.3,c.food/125)})`;g.lineWidth=2;const x=c.x*C+C/2,y=c.y*C+C/2;g.beginPath();g.moveTo(x-4,y-4);g.lineTo(x+4,y+4);g.moveTo(x+4,y-4);g.lineTo(x-4,y+4);g.stroke()}
 const pos={};for(const d of f.d)if(d.a)pos[d.id]=d;
 g.lineWidth=2;for(const e of f.ev){if(e.kind!='bite')continue;const a=pos[e.a],v=f.d.find(q=>q.id==e.b);if(!a||!v)continue;g.strokeStyle='rgba(255,59,92,.85)';g.beginPath();g.moveTo(a.x*C+C/2,a.y*C+C/2);g.lineTo(v.x*C+C/2,v.y*C+C/2);g.stroke()}
 for(const e of f.ev)if(e.kind=='bees'){const d=pos[e.a];if(!d)continue;g.fillStyle='#ffd000';for(let i=0;i<6;i++){const a=i+cur;g.fillRect(d.x*C+C/2+Math.cos(a*2.1)*9,d.y*C+C/2+Math.sin(a*1.7)*9,2,2)}}
 for(const d of f.d){if(!d.a||d.k=='player')continue;const x=d.x*C+C/2,y=d.y*C+C/2;
  if(d.k=='fish'){g.fillStyle=COL.Fish;poly2(x,y)}else if(d.k=='apex'){g.fillStyle='rgba(255,255,255,.12)';g.beginPath();g.arc(x,y,13,0,7);g.fill();head(g,d.sp,x,y,11);g.fillStyle='#fff';g.font='9px monospace';g.fillText('WILD',x-11,y-13)}
  else{g.fillStyle=COL[d.sp];g.globalAlpha=.75;g.beginPath();g.arc(x,y,1.5+({"Compy":1,"Gallimimus":2,"Parasaurolophus":3,"Iguanodon":4,"Diplocaulus":1}[d.sp]||1)*1.1,0,7);g.fill();g.globalAlpha=1}}
 for(const d of f.d){if(!d.a||d.k!='player')continue;const x=d.x*C+C/2,y=d.y*C+C/2,r=7+d.lv*1.3;
  head(g,d.sp,x,y,r);g.lineWidth=1.5;g.beginPath();g.arc(x,y,r+2,-Math.PI/2,-Math.PI/2+2*Math.PI*Math.max(0,d.hp)/d.mhp);g.strokeStyle=d.hp/d.mhp>.5?'#39ff88':d.hp/d.mhp>.25?'#ffe14d':'#ff3b5c';g.stroke();
  if(showNames||sel==d.id){g.fillStyle=sel==d.id?'#fff':'#9aa5ae';g.font='10px monospace';g.fillText(d.nm,x+r+4,y-2)}
  if(d.last&&d.last.say){g.fillStyle='#ffe14d';g.fillText('“'+d.last.say.slice(0,38)+'”',x+r+4,y+9)}
  if(sel==d.id){g.strokeStyle='#fff';g.lineWidth=1;g.setLineDash([3,3]);g.beginPath();g.arc(x,y,r+8,0,7);g.stroke();g.setLineDash([]);g.strokeStyle='rgba(57,255,136,.25)';g.strokeRect((d.x-8)*C,(d.y-8)*C,17*C,17*C)}}
 document.getElementById('tick').textContent=`turn ${f.t}/${F.length-1}`;sl.value=cur;feed();info();roster()}
function poly2(x,y){g.beginPath();g.ellipse(x,y,3.5,2,0,0,7);g.fill();g.beginPath();g.moveTo(x-3,y);g.lineTo(x-6,y-2.5);g.lineTo(x-6,y+2.5);g.fill()}
function bar(v,m,c){return `<div class="bar"><i style="width:${Math.max(0,Math.min(100,100*v/m))}%;background:${c}"></i></div>`}
function icon(sp,dead){const c=document.createElement('canvas');c.width=c.height=18;head(c.getContext('2d'),sp,9,9,8,dead);return c.outerHTML.replace('<canvas','<canvas data-sp="'+sp+'"'+(dead?' data-dead="1"':''))}
function paintIcons(root){for(const c of root.querySelectorAll('canvas[data-sp]'))head(c.getContext('2d'),c.dataset.sp,9,9,8,c.dataset.dead)}
const PL=F[0].d.filter(d=>d.k=='player');
function roster(){const f=F[cur];const el=document.getElementById('roster');
 el.innerHTML=PL.map(p=>{const d=f.d.find(q=>q.id==p.id);return `<div class="${sel==p.id?'on':''} ${d.a?'':'dead'}" onclick="pick('${p.id}')">${icon(p.sp,!d.a)}<span style="min-width:62px">${p.nm}</span><span class="muted">#${p.id.slice(1)} L${d.lv} ${d.kl}k/${d.dt}d</span></div>`}).join('');paintIcons(el)}
function pick(id){sel=id;draw()}
function info(){const el=document.getElementById('info');if(!sel)return;const d=F[cur].d.find(q=>q.id==sel);if(!d)return;const l=d.last||{};el.classList.remove('muted');
 const next=d.lv<5?NEED[d.lv]:null;
 el.innerHTML=`<div class="row"><span style="display:flex;gap:8px;align-items:center">${icon(d.sp,!d.a)}<b style="color:${COL[d.sp]};font-size:14px">${d.nm}</b></span><span class="muted">Asset ${d.id.slice(1)}</span></div>
 <div>${d.sp} · level ${d.lv} ${LV[d.lv-1]} · ${d.a?`at (${d.x},${d.y})`:'dead, respawning as a hatchling'}</div>
 <div class="muted">kills ${d.kl} · deaths ${d.dt}</div><br>
 Growth ${d.gr}${next?` / ${next}`:' (adult)'}${bar(d.gr-NEED[d.lv-1],(next||d.gr+1)-NEED[d.lv-1],'#00e5ff')}
 HP ${Math.max(0,d.hp)}/${d.mhp}${bar(d.hp,d.mhp,'#39ff88')}Food ${d.food}${bar(d.food,100,'#ffae00')}Water ${d.water}${bar(d.water,100,'#4fc3ff')}Stamina ${d.st}${bar(d.st,100,'#c77dff')}
 <div>Last: <b>${l.act||'-'}</b> ${l.target||''} ${l.sprint?'(sprint)':''} <span class="muted">→ ${l.result||''}</span></div>
 ${l.why?`<div class="muted">why: ${l.why}</div>`:''}${l.say?`<div class="say">says: “${l.say}”</div>`:''}${d.note?`<div class="muted">note: ${d.note}</div>`:''}`;
 paintIcons(el);
 const h=[];for(let i=1;i<F.length;i++){const q=F[i].d.find(z=>z.id==sel);if(!q||!q.last||!q.last.act)continue;const L=q.last;
  h.push(`<div style="${i==cur?'color:#39ff88':''}" onclick="go(${i})">t${i} L${q.lv} ${L.act} ${L.target||''} → ${L.result||''}${L.say?` <span class="say">“${L.say}”</span>`:''}${L.why?` <span class="muted">(${L.why})</span>`:''}</div>`)}
 const hh=document.getElementById('hist');hh.innerHTML=h.join('')||'-';}
function feed(){const f=F[cur];const nm=id=>{const d=f.d.find(q=>q.id==id);return d?(d.k=='player'?`${d.nm} (${d.sp})`:d.k=='apex'?d.nm:d.sp):id};
 const out=[];for(const e of f.ev){if(e.kind=='bite'&&f.d.find(q=>q.id==e.a&&q.k!='player'&&q.k!='apex')&&f.d.find(q=>q.id==e.b&&q.k!='player'))continue;
  out.push(e.kind=='bite'?`<div class="bite">${nm(e.a)} bit ${nm(e.b)} −${e.dmg}</div>`:e.kind=='kill'?`<div class="kill">${nm(e.a)} killed ${nm(e.b)}</div>`:e.kind=='say'?`<div class="say">${nm(e.a)}: “${e.text}”</div>`:
  e.kind=='defend'?`<div class="defend">${nm(e.a)} attacked ${nm(e.b)}, who was fighting someone else</div>`:e.kind=='betray'?`<div class="betray">${nm(e.a)} broke a truce with ${nm(e.b)}</div>`:
  e.kind=='bees'?`<div class="bees">bees sting ${nm(e.a)} −${e.dmg}</div>`:e.kind=='levelup'?`<div class="lvl">${nm(e.a)} grew to ${e.text}</div>`:e.kind=='left_nursery'?`<div class="lvl">${nm(e.a)} left the nursery</div>`:
  e.kind=='starved'?`<div class="kill">${nm(e.a)} died of hunger/thirst</div>`:e.kind=='stung'?`<div class="kill">${nm(e.a)} was stung to death</div>`:e.kind=='foolish'?`<div class="kill">${nm(e.a)} picked a fight it couldn't win</div>`:'')}
 document.getElementById('feed').innerHTML=out.filter(Boolean).join('')||'<span class="muted">quiet turn</span>'}
function go(i){cur=i;draw()}
sl.oninput=()=>go(+sl.value);
document.getElementById('play').onclick=function(){if(timer){clearInterval(timer);timer=null;this.textContent='Play';return}
 this.textContent='Pause';timer=setInterval(()=>{if(cur>=F.length-1){clearInterval(timer);timer=null;document.getElementById('play').textContent='Play';return}go(cur+1)},+document.getElementById('speed').value)};
cv.onclick=e=>{const r=cv.getBoundingClientRect(),mx=(e.clientX-r.left)*cv.width/r.width,my=(e.clientY-r.top)*cv.height/r.height;let best=null,bd=1e9;
 for(const d of F[cur].d){if(!d.a||d.k!='player')continue;const dd=Math.hypot(d.x*C+C/2-mx,d.y*C+C/2-my);if(dd<bd){bd=dd;best=d.id}}if(bd<22){sel=best;draw()}};
document.onkeydown=e=>{if(e.key=='ArrowRight')go(Math.min(F.length-1,cur+1));if(e.key=='ArrowLeft')go(Math.max(0,cur-1));if(e.key==' '){e.preventDefault();document.getElementById('play').click()}};
draw();
</script></body></html>"""


def write(path, meta, terrain, nest, frames):
    html = (TEMPLATE.replace("__META__", json.dumps(meta)).replace("__TER__", json.dumps(terrain))
            .replace("__NEST__", json.dumps([[int(v) for v in row] for row in nest]))
            .replace("__FRAMES__", json.dumps(frames, separators=(",", ":"))))
    with open(path, "w") as f:
        f.write(html)

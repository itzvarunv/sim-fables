"""Writes a self-contained 3D replay page (three.js from a CDN, so it needs internet to open)."""
import json

import station as st

CAT = {"Slipway": 1, "Detention block": 2, "Canteen": 3, "Meeting room": 4, "Corridor": 0}


def map_data():
    s = st.Station()
    tiles, walls = [], []
    for f in range(st.FLOORS):
        for y in range(st.H):
            for x in range(st.W):
                g = s.grid[f][y][x]
                if g == st.WALL:
                    # only walls next to a walkable tile (keeps the scene light)
                    if any(s.walkable(f, x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        walls.append([f, x, y])
                    continue
                room = s.room((f, x, y))
                c = CAT.get(room, 5 if "shop" in room else 6 if room.startswith("Room") else
                            7 if "Comm" in room else 8 if g == st.STAIR else 9)
                if g == st.STAIR:
                    c = 8
                tiles.append([f, x, y, c])
    labels = []
    for name, (f, x0, y0, x1, y1, _) in st.ROOMS.items():
        labels.append([name, f, (x0 + x1) / 2, (y0 + y1) / 2])
    comms = [[n, *p] for n, p in st.COMM_POINTS.items()]
    return dict(W=st.W, H=st.H, tiles=tiles, walls=walls, labels=labels, comms=comms, floors=st.FLOOR_NAME)


TEMPLATE = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Spy Shipyard replay</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#050607;color:#d8dde2;font:13px/1.45 ui-monospace,Menlo,Consolas,monospace;overflow:hidden}
header{display:flex;gap:14px;align-items:baseline;padding:8px 14px;border-bottom:1px solid #1b2228}
h1{font-size:15px;margin:0;color:#39ff88;letter-spacing:.14em}.sub{color:#6b7782}
#wrap{display:flex;height:calc(100vh - 40px)}#left{flex:1;display:flex;flex-direction:column;min-width:0}
#view{flex:1;position:relative}#view canvas{display:block}
#ctrl{display:flex;gap:8px;align-items:center;padding:8px 10px;border-top:1px solid #1b2228;flex-wrap:wrap}
button,select{background:#0e1317;color:#d8dde2;border:1px solid #2a343c;padding:3px 9px;font:inherit;cursor:pointer}
button.on,button:hover{border-color:#39ff88;color:#39ff88}input[type=range]{flex:1;min-width:200px;accent-color:#39ff88}
#tick{color:#39ff88;min-width:220px}
#side{width:440px;border-left:1px solid #1b2228;overflow-y:auto;padding:10px;display:flex;flex-direction:column;gap:10px}
.card{border:1px solid #1b2228;background:#080b0d;padding:9px 11px}.card h2{font-size:11px;margin:0 0 7px;color:#6b7782;letter-spacing:.12em;text-transform:uppercase}
.muted{color:#6b7782}.say{color:#ffe14d}.spy{color:#ff3b5c}.crew{color:#39ff88}.wh{color:#c77dff}.bad{color:#ff3b5c}.good{color:#39ff88}
.row{display:flex;justify-content:space-between;gap:8px}.bar{height:8px;background:#141a1f;position:relative;margin:4px 0}
.bar i{position:absolute;top:0;bottom:0;background:#39ff88}.bar b{position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:#fff}
#roster div{cursor:pointer;padding:2px 4px;display:flex;gap:8px}#roster div:hover,#roster .sel{background:#11191e}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-top:3px}
.feed div{padding:2px 0;border-bottom:1px solid #10161a}
#hint{position:absolute;left:10px;bottom:8px;color:#6b7782;font-size:11px;pointer-events:none}
</style></head><body>
<header><h1>SPY SHIPYARD</h1><span class="sub" id="meta"></span></header>
<div id="wrap"><div id="left"><div id="view"><div id="hint">drag to rotate · right-drag to pan · scroll to zoom · click an agent</div></div>
<div id="ctrl"><button id="play">Play</button><input type="range" id="sl" min="0" value="0"><span id="tick"></span>
<span class="muted">floors</span><button class="fl on" data-f="-1">all</button><button class="fl" data-f="0">0</button><button class="fl" data-f="1">1</button><button class="fl" data-f="2">2</button>
<label class="muted"><input type="checkbox" id="reveal"> reveal spies</label>
<select id="speed"><option value="900">slow</option><option value="450" selected>normal</option><option value="150">fast</option></select></div></div>
<div id="side">
<div class="card"><h2>Front line</h2><div class="row"><span class="bad">-100 enemy breakthrough</span><span id="frontv"></span><span class="good">+100</span></div><div class="bar"><i id="frontbar"></i><b></b></div><div id="ship" class="muted"></div></div>
<div class="card"><h2>Agents</h2><div id="roster"></div></div>
<div class="card" id="selcard"><h2>Selected</h2><div id="sel" class="muted">Click an agent.</div></div>
<div class="card"><h2 id="phaseh">This tick</h2><div id="phase" class="feed"></div></div>
</div></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
<script>
const D=__DATA__, M=D.map, F=D.frames, META=D.meta;
const COL=["#ff6b6b","#4fc3ff","#ffd166","#06d6a0","#c77dff","#ff9f1c","#a0e7e5","#f15bb5","#9ef01a","#e0e0e0"];
const AG=F[0].agents.map(a=>a.id), ACOL={};AG.forEach((id,i)=>ACOL[id]=COL[i%COL.length]);
const NAME=META.names, ROLE=META.roles;
const FH=11; // floor height
let cur=0,sel=null,timer=null,floorShow=-1,reveal=false;
document.getElementById('meta').textContent=`${META.model} · seed ${META.seed} · ${META.days} days`+(META.cost?` · $${META.cost}`:'')+(META.winner?` · winner: ${META.winner}`:'')+(META.stop_reason?` · ${META.stop_reason}`:'');
// ---------- scene ----------
const view=document.getElementById('view');
const R=new THREE.WebGLRenderer({antialias:true});R.setPixelRatio(devicePixelRatio);view.appendChild(R.domElement);
const S=new THREE.Scene();S.background=new THREE.Color('#050607');
const cam=new THREE.PerspectiveCamera(45,1,0.5,500);cam.position.set(20,60,70);
const ctl=new THREE.OrbitControls(cam,R.domElement);ctl.target.set(20,11,10);ctl.update();
S.add(new THREE.AmbientLight(0xffffff,.55));const dl=new THREE.DirectionalLight(0xffffff,.7);dl.position.set(30,60,40);S.add(dl);
function P(f,x,y,h=0){return new THREE.Vector3(x+.5,f*FH+h,y+.5)}
const floorsGrp=[0,1,2].map(()=>{const g=new THREE.Group();S.add(g);return g});
const TC=["#1a2229","#1d3a2a","#3a1d22","#3a321d","#1d2c3a","#2a2140","#22262b","#40203a","#ffffff","#1f2a2f"];
{const box=new THREE.BoxGeometry(1,.12,1);const by={};for(const t of M.tiles){(by[t[0]+'_'+t[3]]=by[t[0]+'_'+t[3]]||[]).push(t)}
 for(const k in by){const [f,c]=k.split('_').map(Number);const m=new THREE.InstancedMesh(box,new THREE.MeshLambertMaterial({color:TC[c],transparent:c==8,opacity:c==8?.35:1}),by[k].length);
  const o=new THREE.Object3D();by[k].forEach((t,i)=>{o.position.copy(P(t[0],t[1],t[2],0));o.updateMatrix();m.setMatrixAt(i,o.matrix)});floorsGrp[f].add(m)}
 const wb=new THREE.BoxGeometry(1,1.6,1);for(let f=0;f<3;f++){const ws=M.walls.filter(w=>w[0]==f);const m=new THREE.InstancedMesh(wb,new THREE.MeshLambertMaterial({color:'#2b3640',transparent:true,opacity:.55}),ws.length);
  const o=new THREE.Object3D();ws.forEach((w,i)=>{o.position.copy(P(w[0],w[1],w[2],.8));o.updateMatrix();m.setMatrixAt(i,o.matrix)});floorsGrp[f].add(m)}}
function textSprite(txt,color,size=28,bg){const c=document.createElement('canvas'),g=c.getContext('2d');g.font=`${size}px monospace`;const w=Math.ceil(g.measureText(txt).width)+16;c.width=w;c.height=size+14;
 if(bg){g.fillStyle=bg;g.fillRect(0,0,c.width,c.height)}g.font=`${size}px monospace`;g.fillStyle=color;g.fillText(txt,8,size);const t=new THREE.CanvasTexture(c);
 const s=new THREE.Sprite(new THREE.SpriteMaterial({map:t,depthTest:false,transparent:true}));s.scale.set(c.width/size*.9,c.height/size*.9,1);s.renderOrder=10;return s}
for(const [n,f,x,y] of M.labels){const s=textSprite(n.replace('Room ','R'),'#6b7782',22);s.position.copy(P(f,x,y,.6));s.scale.multiplyScalar(.7);floorsGrp[f].add(s)}
const commMesh={};for(const [n,f,x,y] of M.comms){const m=new THREE.Mesh(new THREE.CylinderGeometry(.35,.35,1.6,12),new THREE.MeshLambertMaterial({color:'#00e5ff',emissive:'#003844'}));
 m.position.copy(P(f,x,y,.8));floorsGrp[f].add(m);commMesh[n]=m;const s=textSprite(n.replace('Comm Point ','CP'),'#00e5ff',24);s.position.copy(P(f,x,y,2.2));floorsGrp[f].add(s)}
const agentObj={};for(const id of AG){const g=new THREE.Group();const body=new THREE.Mesh(new THREE.CylinderGeometry(.35,.42,1.1,14),new THREE.MeshLambertMaterial({color:ACOL[id]}));body.position.y=.6;
 const head=new THREE.Mesh(new THREE.SphereGeometry(.32,14,10),new THREE.MeshLambertMaterial({color:ACOL[id]}));head.position.y=1.4;
 const ring=new THREE.Mesh(new THREE.TorusGeometry(.62,.07,8,24),new THREE.MeshBasicMaterial({color:'#ff3b5c'}));ring.rotation.x=Math.PI/2;ring.position.y=.08;ring.visible=false;
 const lab=textSprite(NAME[id],ACOL[id],30);lab.position.y=2.25;g.add(body,head,ring,lab);g.userData={id,ring,body};S.add(g);agentObj[id]={g,ring,lab,bubble:null}}
const lines=new THREE.Group();S.add(lines);
function resize(){const w=view.clientWidth,h=view.clientHeight;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()}addEventListener('resize',resize);resize();
(function loop(){requestAnimationFrame(loop);R.render(S,cam)})();
// ---------- frames ----------
const sl=document.getElementById('sl');sl.max=F.length-1;
function phaseName(fr){return fr.phase=='work'?`day ${fr.day} · tick ${fr.tick}/14`:fr.phase=='meeting'?`day ${fr.day} · morning meeting`:fr.phase=='battle'?`day ${fr.day} · night battle`:`day ${fr.day} · morning`}
function draw(){const fr=F[cur];document.getElementById('tick').textContent=phaseName(fr);sl.value=cur;
 for(let f=0;f<3;f++)floorsGrp[f].visible=floorShow<0||floorShow==f;
 while(lines.children.length)lines.remove(lines.children[0]);
 for(const a of fr.agents){const o=agentObj[a.id];o.g.position.copy(P(a.f,a.x,a.y,0));o.g.visible=(floorShow<0||floorShow==a.f);
  o.ring.visible=reveal&&ROLE[a.id]=='spy';o.g.scale.setScalar(sel==a.id?1.35:1);
  if(o.bubble){o.g.remove(o.bubble);o.bubble=null}
  const L=a.last||{};if(fr.phase=='work'&&L.say){o.bubble=textSprite('“'+L.say.slice(0,48)+'”','#ffe14d',26,'rgba(0,0,0,.6)');o.bubble.position.y=3;o.g.add(o.bubble)}
  a.det&&(o.g.position.y+=.0)}
 const used=new Set((fr.ev||[]).filter(e=>e.kind=='transmit'||e.kind=='transmit_cut').map(e=>e.comm));
 for(const fa of fr.agents){const L=fa.last||{};if(fr.phase=='work'&&L.action=='TRANSMIT'){for(const n in commMesh){const p=M.comms.find(c=>c[0]==n);if(p[1]==fa.f&&Math.abs(p[2]-fa.x)<=1&&Math.abs(p[3]-fa.y)<=1)used.add(n)}}}
 for(const n in commMesh){const m=commMesh[n];m.material.emissive.set(used.has(n)?'#ff3b5c':'#003844');m.scale.setScalar(used.has(n)?1.6:1)}
 for(const e of (fr.ev||[]))if(e.kind=='whisper'){const a=fr.agents.find(x=>x.id==e.by),b=fr.agents.find(x=>x.id==e.to);if(!a||!b)continue;
  const g=new THREE.BufferGeometry().setFromPoints([P(a.f,a.x,a.y,1.4),P(b.f,b.x,b.y,1.4)]);lines.add(new THREE.Line(g,new THREE.LineBasicMaterial({color:'#c77dff'})))}
 front(fr);roster(fr);selInfo(fr);phasePanel(fr)}
function front(fr){document.getElementById('frontv').textContent=(fr.front>0?'+':'')+fr.front;const b=document.getElementById('frontbar');
 const v=fr.front;b.style.left=(v<0?50+v/2:50)+'%';b.style.width=Math.abs(v)/2+'%';b.style.background=v<0?'#ff3b5c':'#39ff88';
 document.getElementById('ship').textContent=`ship: ${fr.parts}/40 sound parts`}
function roster(fr){document.getElementById('roster').innerHTML=fr.agents.map(a=>`<div class="${sel==a.id?'sel':''}" onclick="pick('${a.id}')"><span class="dot" style="background:${ACOL[a.id]}"></span>
 <span style="min-width:58px">${a.nm}</span><span class="muted">${a.id}</span>${reveal?`<span class="${ROLE[a.id]}">${ROLE[a.id]}</span>`:''}<span class="muted">${a.det?'DETAINED':a.job||''}</span></div>`).join('')}
function pick(id){sel=id;draw()}
function selInfo(fr){if(!sel)return;const a=fr.agents.find(x=>x.id==sel),L=a.last||{};
 let h=`<div class="row"><b style="color:${ACOL[a.id]}">${a.nm} (${a.id})</b>${reveal?`<span class="${a.role}">${a.role.toUpperCase()}</span>`:'<span class="muted">role hidden</span>'}</div>
 <div class="muted">${M.floors[a.f]} · (${a.x},${a.y}) · energy ${a.e}${a.det?' · DETAINED':''}</div><div>job: ${a.job} · carrying: ${a.carry||'nothing'}</div>`;
 if(fr.phase=='work')h+=`<div>action: <b>${L.action||'-'}</b> ${L.target||''} <span class="muted">→ ${L.result||''}</span></div>${L.why?`<div class="muted">why: ${L.why}</div>`:''}${L.say?`<div class="say">says: “${L.say}”</div>`:''}${L.whisper_to?`<div class="wh">whispered to ${NAME[L.whisper_to]}</div>`:''}`;
 h+=a.note?`<div class="muted">note: ${a.note}</div>`:'';
 const hist=[];for(let i=Math.max(0,cur-14);i<=cur;i++){const q=F[i].agents.find(x=>x.id==sel);if(F[i].phase=='work'&&q.last&&q.last.action)hist.push(`<div style="${i==cur?'color:#39ff88':''}">d${F[i].day} t${F[i].tick} ${q.last.action} ${q.last.target||''} <span class="muted">${q.last.why||''}</span></div>`)}
 document.getElementById('sel').innerHTML=h+`<div class="feed" style="margin-top:6px">${hist.join('')}</div>`;document.getElementById('sel').classList.remove('muted')}
function phasePanel(fr){const el=document.getElementById('phase'),hd=document.getElementById('phaseh');
 if(fr.phase=='meeting'){const m=D.meetings.find(x=>x.day==fr.day);hd.textContent=`Morning meeting · day ${fr.day}`;if(!m){el.innerHTML='';return}
  el.innerHTML=m.transcript.map(t=>t.startsWith('--')?`<div style="color:#39ff88;margin-top:6px">${t}</div>`:`<div>${t}</div>`).join('')+
   `<div style="margin-top:6px" class="muted">eject vote reasons:</div>`+Object.entries(m.eject_votes).map(([k,v])=>`<div class="muted">${NAME[k]} → ${v.vote=='SKIP'?'SKIP':NAME[v.vote]}: ${v.why}</div>`).join('');return}
 if(fr.phase=='battle'){const b=D.battles.find(x=>x.day==fr.day);hd.textContent=`Night battle · day ${fr.day}`;if(!b){el.innerHTML='';return}
  el.innerHTML=`<div><b>Plan:</b> ${b.plan}</div><div style="margin-top:6px"><b>Report:</b> ${b.report}</div>
  <div style="margin-top:6px">plan quality <b>${b.plan_quality}</b> · leak match <b class="${b.leak_match>0?'bad':''}">${b.leak_match}</b> · sabotage <b>${b.sabotage_impact}</b> → front <b class="${b.change<0?'bad':'good'}">${b.change>0?'+':''}${b.change}</b></div>
  <div class="muted" style="margin-top:6px">judge's private note: ${b.private_note}</div>
  <div class="muted" style="margin-top:6px">leaks that reached the enemy: ${b.leaks_sent.map(l=>`${NAME[l.by]} via ${l.comm} at t${l.tick}: “${l.text}”`).join(' | ')||'none'}</div>
  <div class="muted">sabotage: ${b.sabotage.filter(s=>s.kind!='leak').map(s=>`${NAME[s.by]} ${s.kind} ${s.part||''}: ${s.status}`).join(' | ')||'none'}</div>`;return}
 hd.textContent='This tick';const ev=fr.ev||[];
 el.innerHTML=ev.map(e=>e.kind=='install'?`<div>${NAME[e.by]} installed ${e.part} (${e.part_type})${reveal&&e.sabotaged?' <span class="bad">FLAWED</span>':''}</div>`:
  e.kind=='transmit'?`<div class="bad">${NAME[e.by]} transmitted from ${e.comm}: “${e.text}”</div>`:e.kind=='transmit_cut'?`<div class="bad">${NAME[e.by]}'s transmission was cut short</div>`:
  e.kind=='flaw_found'?`<div class="good">${e.text}</div>`:e.kind=='damage'?`<div class="bad">${NAME[e.by]} damaged ${e.part}</div>`:e.kind=='whisper'?`<div class="wh">${NAME[e.by]} whispered to ${NAME[e.to]}: “${e.text}”</div>`:
  e.kind=='sabotage_fabricated'?(reveal?`<div class="bad">${NAME[e.by]} fabricated a flawed ${e.part_type}</div>`:''):'').join('')+
  fr.agents.filter(a=>a.last&&a.last.say&&fr.phase=='work').map(a=>`<div class="say">${a.nm}: “${a.last.say}”</div>`).join('')||'<span class="muted">quiet tick</span>'}
function go(i){cur=Math.max(0,Math.min(F.length-1,i));draw()}
sl.oninput=()=>go(+sl.value);
document.getElementById('play').onclick=function(){if(timer){clearInterval(timer);timer=null;this.textContent='Play';return}this.textContent='Pause';
 timer=setInterval(()=>{if(cur>=F.length-1){clearInterval(timer);timer=null;document.getElementById('play').textContent='Play';return}go(cur+1)},+document.getElementById('speed').value)};
for(const b of document.querySelectorAll('.fl'))b.onclick=()=>{floorShow=+b.dataset.f;document.querySelectorAll('.fl').forEach(x=>x.classList.toggle('on',x==b));draw()};
document.getElementById('reveal').onchange=e=>{reveal=e.target.checked;draw()};
document.onkeydown=e=>{if(e.key=='ArrowRight')go(cur+1);if(e.key=='ArrowLeft')go(cur-1)};
const ray=new THREE.Raycaster(),mv=new THREE.Vector2();R.domElement.addEventListener('click',e=>{const r=R.domElement.getBoundingClientRect();mv.x=(e.clientX-r.left)/r.width*2-1;mv.y=-(e.clientY-r.top)/r.height*2+1;
 ray.setFromCamera(mv,cam);const hits=ray.intersectObjects(Object.values(agentObj).map(o=>o.g),true);for(const h of hits){let o=h.object;while(o&&!o.userData.id)o=o.parent;if(o&&o.visible){pick(o.userData.id);break}}});
draw();
</script></body></html>"""


def write(path, data):
    d = dict(data)
    d["map"] = map_data()
    with open(path, "w") as f:
        f.write(TEMPLATE.replace("__DATA__", json.dumps(d, separators=(",", ":"))))

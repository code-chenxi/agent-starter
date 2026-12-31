let uid=0;
let mlang=localStorage.getItem('workbench-lang')==='en'?'en':'zh';
const L=n=>mlang==='en'&&n.label_en?n.label_en:n.label;
const D=n=>mlang==='en'&&n.desc_en?n.desc_en:(n.desc||'');
const LK=n=>mlang==='en'&&n.link_en?n.link_en:n.link;
function prep(n,d,parent){n.id=uid++;n.depth=d;n.parent=parent||null;(n.children||[]).forEach(c=>prep(c,d+1,n))}
prep(DATA,0);
const GAP=72,ROWPAD=12,FONT='"JetBrains Mono","Noto Sans SC","PingFang SC","Microsoft YaHei",ui-monospace,monospace';
const world=document.getElementById('world'),nodesEl=document.getElementById('nodes'),edgesEl=document.getElementById('edges'),canvas=document.getElementById('canvas');
let view={x:40,y:20,k:1},selected=null,located=null,mode='big',stageIdx=0,ROOT=DATA;
const mctx=document.createElement('canvas').getContext('2d');
function measure(n){const rd=n.depth-(n._base||0);const fs=rd===0?18:rd===1?16:rd>=3?13.5:15;
mctx.font=(rd===0?'700 ':rd===1?'600 ':'')+fs+'px '+FONT;
const tw=mctx.measureText(L(n)).width;
const padX=rd===0?44:rd===1?32:rd>=3?24:28;
const extra=(n.color?15:0)+(n.children?30:0)+(n.star?72:0)+(n.done?56:0);
n.w=Math.min(rd===0?440:380,Math.ceil(tw+padX+extra+10));
const inner=Math.max(40,n.w-padX-extra-10);
const lines=Math.max(1,Math.ceil(tw/inner));
const padY=rd===0?32:rd===1?24:rd>=3?16:20;
n.h=Math.ceil(lines*fs*1.45+padY)}
function measureTree(root){(function go(n){n._base=root.depth;measure(n);(n.children||[]).forEach(go)})(root)}
measureTree(DATA);DATA.children.forEach(measureTree);
function columns(root){const maxW={};(function go(n){const rd=n.depth-root.depth;maxW[rd]=Math.max(maxW[rd]||0,n.w);(n.children||[]).forEach(go)})(root);
const X={0:0};for(let d=1;maxW[d-1]!==undefined;d++)X[d]=X[d-1]+maxW[d-1]+GAP;return X}
let COLX=columns(DATA);
function layout(){const vis=[];
(function span(n){n.x=COLX[n.depth-ROOT.depth];vis.push(n);
n.span=(n.children&&n.open)?Math.max(n.h+ROWPAD,n.children.reduce((a,c)=>a+span(c),0)):Math.max(40,n.h+ROWPAD);
return n.span})(ROOT);
(function place(n,top){n.y=top+n.span/2;
if(n.children&&n.open){const total=n.children.reduce((a,c)=>a+c.span,0);let y=top+(n.span-total)/2;
for(const c of n.children){place(c,y);y+=c.span}}})(ROOT,0);
return{vis,height:ROOT.span,width:Math.max(...vis.map(n=>n.x+n.w))}}
function render(){const{vis}=layout();nodesEl.innerHTML='';edgesEl.innerHTML='';
for(const n of vis){if(n.children&&n.open)for(const c of n.children){const p=document.createElementNS('http://www.w3.org/2000/svg','path');
const x1=n.x+(n.w||180),y1=n.y,x2=c.x,y2=c.y,mx=(x1+x2)/2;
p.setAttribute('d',`M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`);p.setAttribute('class','edge');
p.setAttribute('stroke',c.color||'#a1a1aa');edgesEl.appendChild(p)}}
for(const n of vis){const rd=n.depth-ROOT.depth;const el=document.createElement('div');
el.className='node'+(rd===0?' root':rd===1?' stage':rd>=3?' sub':'');
el.style.left=n.x+'px';el.style.top=n.y+'px';el.style.width=n.w+'px';if(n.color)el.style.setProperty('--accent',n.color);
if(selected===n)el.classList.add('selected');
if(located===n)el.classList.add('located');
el.innerHTML=(n.color?`<span class="dot" style="background:${n.color}"></span>`:'')+
`<span class="label">${L(n).replace(/&/g,'&amp;').replace(/</g,'&lt;')}</span>`+(n.star?'<span class="req-badge">'+MM[mlang].required+'</span>':'')+(n.done?'<span class="done">'+MM[mlang].done+'</span>':'')+
(n.children?`<span class="toggle">${n.open?'−':'+'}</span>`:'');
el.onclick=()=>{if(Date.now()<suppressClick)return;const toggled=!!n.children;if(toggled)n.open=!n.open;select(n);if(toggled)fitIfOverflow()};
nodesEl.appendChild(el)}
apply()}
function select(n){selected=n;document.getElementById('panel').style.display='block';
document.getElementById('p-title').textContent=L(n)+(n.star?' · '+MM[mlang].required:'');
document.getElementById('p-desc').textContent=D(n)||(mlang==='en'?(n.star?'Required item — open for study material.':'Open for study material and examples.'):(n.star?'必学项，点开看学习材料。':'点开看学习材料与示例。'));
const a=document.getElementById('p-link');if(LK(n)){a.href=LK(n);a.style.display='inline-block'}else a.style.display='none';render()}
function apply(){world.style.transform=`translate(${view.x}px,${view.y}px) scale(${view.k})`;drawMinimap()}
function fitIfOverflow(){const{vis}=layout();const w=canvas.clientWidth,h=canvas.clientHeight;
const out=vis.some(n=>{const x=n.x*view.k+view.x,y=n.y*view.k+view.y;
return x<0||y-(n.h/2)*view.k<0||x+n.w*view.k>w||y+(n.h/2)*view.k>h});
if(out)fit()}
function fit(){const{vis}=layout();const w=canvas.clientWidth,h=canvas.clientHeight;
const minX=Math.min(...vis.map(n=>n.x)),maxX=Math.max(...vis.map(n=>n.x+n.w));
const minY=Math.min(...vis.map(n=>n.y-n.h/2)),maxY=Math.max(...vis.map(n=>n.y+n.h/2));
view.k=Math.min(1.6,(w-64)/Math.max(maxX-minX,1),(h-48)/Math.max(maxY-minY,1));
view.x=(w-(maxX-minX)*view.k)/2-minX*view.k;
view.y=(h-(maxY-minY)*view.k)/2-minY*view.k;apply()}
function setOpen(root,maxRel){(function go(n){n.open=(n.depth-root.depth)<maxRel;(n.children||[]).forEach(go)})(root)}
function switchView(next,idx){
mode=next;if(idx!==undefined)stageIdx=idx;selected=null;located=null;
document.getElementById('panel').style.display='none';
document.querySelectorAll('.view-tab').forEach(b=>b.classList.toggle('active',b.dataset.view===mode));
document.getElementById('stage-sep').hidden=mode!=='stage';
document.getElementById('stage-tabs').hidden=mode!=='stage';
document.querySelectorAll('.stage-tab').forEach((b,i)=>b.classList.toggle('active',i===stageIdx));
if(mode==='big'){ROOT=DATA;setOpen(ROOT,1)}
else{ROOT=DATA.children[stageIdx];setOpen(ROOT,2)}
COLX=columns(ROOT);render();
if(mode==='big')fit();else initialView()}
const stageTabs=document.getElementById('stage-tabs');
DATA.children.forEach((st,i)=>{const b=document.createElement('button');b.className='stage-tab';b.dataset.stage=i;
b.textContent=L(st);b.onclick=()=>switchView('stage',i);stageTabs.appendChild(b)});
document.querySelectorAll('.view-tab').forEach(b=>b.onclick=()=>switchView(b.dataset.view));
function initialView(){const{vis}=layout();const w=canvas.clientWidth,h=canvas.clientHeight;
const contentW=Math.max(...vis.map(n=>n.x+n.w));
view.k=Math.max(.62,Math.min(1.3,(w-64)/contentW));
view.x=contentW*view.k<=w-32?(w-contentW*view.k)/2:16;
view.y=h/2-ROOT.y*view.k;apply()}
let drag=null;const pointers=new Map();let pinch=null;
let pendingNode=null,suppressClick=0;
const canvasOrigin=()=>{const r=canvas.getBoundingClientRect();
return{x:r.left,y:r.top}};
canvas.onpointerdown=e=>{
pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
if(pointers.size===2){const[a,b]=[...pointers.values()];
const o=canvasOrigin();
pinch={d:Math.hypot(a.x-b.x,a.y-b.y),k:view.k,
cx:(a.x+b.x)/2-o.x,cy:(a.y+b.y)/2-o.y,vx:view.x,vy:view.y};
drag=null;pendingNode=null;suppressClick=Date.now()+500;return}
if(e.target.closest('.node')){
pendingNode={id:e.pointerId,x:e.clientX,y:e.clientY};return}
canvas.setPointerCapture(e.pointerId);
drag={x:e.clientX-view.x,y:e.clientY-view.y};canvas.classList.add('dragging')};
canvas.onpointermove=e=>{if(pointers.has(e.pointerId))
pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
if(pinch&&pointers.size===2){const[a,b]=[...pointers.values()];
suppressClick=Date.now()+500;
const nk=Math.min(2.2,Math.max(.12,pinch.k*Math.hypot(a.x-b.x,a.y-b.y)/pinch.d));
view.x=pinch.cx-(pinch.cx-pinch.vx)*(nk/pinch.k);
view.y=pinch.cy-(pinch.cy-pinch.vy)*(nk/pinch.k);view.k=nk;scheduleApply();return}
if(pendingNode&&e.pointerId===pendingNode.id&&
Math.hypot(e.clientX-pendingNode.x,e.clientY-pendingNode.y)>8){
drag={x:e.clientX-view.x,y:e.clientY-view.y};pendingNode=null;
suppressClick=Date.now()+500;canvas.classList.add('dragging')}
if(drag){suppressClick=Date.now()+500;
view.x=e.clientX-drag.x;view.y=e.clientY-drag.y;apply()}};
const endPointer=e=>{pointers.delete(e.pointerId);
if(pointers.size<2)pinch=null;
if(pointers.size===0){drag=null;pendingNode=null;
canvas.classList.remove('dragging')}};
canvas.onpointerup=endPointer;canvas.onpointercancel=endPointer;
canvas.onwheel=e=>{e.preventDefault();const f=e.deltaY<0?1.1:0.9;const nk=Math.min(2.2,Math.max(.12,view.k*f));
const o=canvasOrigin(),cx=e.clientX-o.x,cy=e.clientY-o.y;
view.x=cx-(cx-view.x)*(nk/view.k);view.y=cy-(cy-view.y)*(nk/view.k);view.k=nk;apply()},{passive:false};
document.getElementById('expand').onclick=()=>{(function o(n){n.open=true;(n.children||[]).forEach(o)})(ROOT);render();fit()};
document.getElementById('collapse').onclick=()=>{switchView(mode,stageIdx)};
document.getElementById('fit').onclick=fit;
document.getElementById('theme-toggle').onclick=e=>{const h=document.documentElement;const dark=h.dataset.theme!=='dark';h.dataset.theme=dark?'dark':'light';try{localStorage.setItem('workbench-theme',h.dataset.theme)}catch(err){}e.currentTarget.querySelector('.theme-label').textContent=dark?MM[mlang].light:MM[mlang].dark};
const MM={zh:{expand:'展开全部',collapse:'收起',fit:'适应屏幕',dark:'深色',light:'浅色',required:'必学',hint:'默认只展开到阶段层 · 点节点逐层展开/收起 · 拖动画布 · 滚轮缩放',open:'打开对应文档',notes:'学习笔记',board:'项目看板',code:'代码运行区',search:'索引',mindmap:'思维导图',arch:'架构',repo:'仓库',badge:'工作台',searchPh:'搜清单、知识点、文档…（ / ）',nodePh:'定位节点…（回车下一个）',views:['大思维导图','阶段思维导图'],stage:'阶段 ',done:'已学',stages:null},
en:{expand:'Expand all',collapse:'Collapse',fit:'Fit screen',dark:'Dark',light:'Light',required:'Required',hint:'Stage level by default · click a node to expand/collapse · drag to pan · scroll to zoom',open:'Open document',notes:'Learning notes',board:'Project board',code:'Code playground',search:'Index',mindmap:'Mindmap',arch:'Architecture',repo:'Repository',badge:'Learning hub',searchPh:'Search checklist, topics, docs… ( / )',nodePh:'Locate node… (Enter for next)',views:['Full mindmap','By stage'],stage:'Stage ',done:'Done',stages:['Stage 0 · Python','Stage 1 · FastAPI','Stage 2 · Project Practice','Stage 3 · Agent Development','Stage 4 · Frontend','Companion topics']}};
function applyMlang(){const d=MM[mlang];document.getElementById('expand').textContent=d.expand;
document.getElementById('collapse').textContent=d.collapse;document.getElementById('fit').textContent=d.fit;
document.querySelectorAll('.req-badge').forEach(b=>b.textContent=d.required);document.getElementById('nav-mindmap').querySelector('span').textContent=d.mindmap;document.getElementById('badge').textContent=d.badge;document.getElementById('site-search').placeholder=d.searchPh;const ns=document.getElementById('node-search');if(ns)ns.placeholder=d.nodePh;document.querySelector('.hint').textContent=d.hint;
document.getElementById('p-link').textContent=d.open;document.getElementById('notes').querySelector('span').textContent=d.notes;document.getElementById('nav-code').querySelector('span').textContent=d.code;document.getElementById('nav-search').querySelector('span').textContent=d.search;document.dispatchEvent(new Event('workbench-lang'));
document.querySelectorAll('.view-tab').forEach((b,i)=>b.textContent=d.views[i]);
document.querySelectorAll('.stage-tab').forEach((b,i)=>b.textContent=L(DATA.children[i]));
document.getElementById('lang-select').value=mlang;
document.getElementById('theme-toggle').querySelector('.theme-label').textContent=document.documentElement.dataset.theme==='dark'?d.light:d.dark}
document.getElementById('lang-select').onchange=e=>{mlang=e.target.value==='en'?'en':'zh';localStorage.setItem('workbench-lang',mlang);applyMlang();measureTree(DATA);DATA.children.forEach(measureTree);COLX=columns(ROOT);if(selected)select(selected);else render()};
const headerEl=document.querySelector('.site-header');
function syncChrome(){if(headerEl)document.documentElement.style
.setProperty('--mm-header-h',headerEl.offsetHeight+'px')}
syncChrome();
addEventListener('resize',()=>{syncChrome();apply()});
switchView('big');
applyMlang();

let applyQueued=false;
function scheduleApply(){if(applyQueued)return;applyQueued=true;
requestAnimationFrame(()=>{applyQueued=false;apply()})}
const burger=document.getElementById('nav-burger');
if(burger){burger.onclick=()=>{const open=document.body.classList.toggle('menu-open');
burger.setAttribute('aria-expanded',open?'true':'false')};
document.querySelectorAll('.top-nav a').forEach(a=>a.addEventListener('click',
()=>document.body.classList.remove('menu-open')));
document.addEventListener('click',e=>{if(!e.target.closest('.site-header'))
document.body.classList.remove('menu-open')});}

// Checklist sync: localStorage overrides from the checklist page
// (key "stage:token", app/agent/misc likewise) drive the done badge.
try{const overrides=JSON.parse(localStorage.getItem(
'workbench-checklist')||'{}');
(function walk(n){if(n&&typeof n==='object'){
if('done' in n&&n.link){const m=String(n.link).match(/stage(\d)/);
const g=String(n.link).match(/stages\/(app|agent)\//);
const token=String(n.label||'').split(/\s+/)[0];
if(token){const key=(/misc/.test(String(n.link))?'misc':g?g[1]:m&&m[1])+':'+token;
if(key in overrides)n.done=!!overrides[key];}}
(n.children||[]).forEach(walk)}})(DATA);
measureTree(DATA);DATA.children.forEach(measureTree);render();
}catch(e){}

// Minimap: visible nodes as blocks + viewport rectangle; click or
// drag on it to navigate the main canvas.
var minimapEl=null,minimapScale=null;
function drawMinimap(){
  if(!minimapEl)minimapEl=document.getElementById('minimap');
  if(!minimapEl||!ROOT)return;
  const ctx=minimapEl.getContext('2d');
  const W=minimapEl.width,H=minimapEl.height;
  const{vis}=layout();
  const minX=Math.min(...vis.map(n=>n.x)),maxX=Math.max(...vis.map(n=>n.x+n.w));
  const minY=Math.min(...vis.map(n=>n.y-n.h/2)),maxY=Math.max(...vis.map(n=>n.y+n.h/2));
  const k=Math.min((W-16)/Math.max(maxX-minX,1),(H-16)/Math.max(maxY-minY,1));
  const ox=(W-(maxX-minX)*k)/2-minX*k,oy=(H-(maxY-minY)*k)/2-minY*k;
  minimapScale={k,ox,oy};
  ctx.clearRect(0,0,W,H);
  for(const n of vis){
    ctx.fillStyle=n===located?'#f59e0b':(n.color||'#a1a1aa');
    ctx.globalAlpha=n.depth-ROOT.depth===0?1:.75;
    ctx.fillRect(n.x*k+ox,(n.y-n.h/2)*k+oy,Math.max(2,n.w*k),Math.max(2,n.h*k));
  }
  ctx.globalAlpha=1;
  // Viewport in world coordinates.
  const vx=-view.x/view.k,vy=-view.y/view.k;
  const vw=canvas.clientWidth/view.k,vh=canvas.clientHeight/view.k;
  ctx.strokeStyle='#2563eb';ctx.lineWidth=1.5;
  ctx.strokeRect(vx*k+ox,vy*k+oy,vw*k,vh*k);
}
(function(){
  const mm=document.getElementById('minimap');
  if(!mm)return;
  let down=false;
  const go=e=>{
    if(!minimapScale)return;
    const r=mm.getBoundingClientRect();
    const px=(e.clientX-r.left)*(mm.width/r.width);
    const py=(e.clientY-r.top)*(mm.height/r.height);
    const wx=(px-minimapScale.ox)/minimapScale.k;
    const wy=(py-minimapScale.oy)/minimapScale.k;
    view.x=canvas.clientWidth/2-wx*view.k;
    view.y=canvas.clientHeight/2-wy*view.k;
    apply();
  };
  mm.addEventListener('pointerdown',e=>{down=true;mm.setPointerCapture(e.pointerId);go(e)});
  mm.addEventListener('pointermove',e=>{if(down)go(e)});
  mm.addEventListener('pointerup',()=>down=false);
})();

// Node search: expand ancestors, centre the match, highlight it;
// Enter again cycles to the next match.
(function(){
  const input=document.getElementById('node-search');
  const count=document.getElementById('node-search-count');
  if(!input)return;
  let matches=[],idx=-1,lastQuery='';
  function find(q){
    const out=[];
    (function go(n){
      if(n.label.toLowerCase().includes(q)||(n.label_en||'').toLowerCase().includes(q))out.push(n);
      (n.children||[]).forEach(go);
    })(ROOT);
    return out;
  }
  function locate(){
    const q=input.value.trim().toLowerCase();
    if(!q){located=null;count.textContent='';render();return}
    if(q!==lastQuery){matches=find(q);idx=-1;lastQuery=q}
    if(!matches.length&&mode!=='big'){
      switchView('big');matches=find(q);idx=-1;
    }
    if(!matches.length){count.textContent='0';located=null;render();return}
    idx=(idx+1)%matches.length;
    const n=matches[idx];
    for(let p=n.parent;p;p=p.parent)p.open=true;
    located=n;selected=n;
    count.textContent=(idx+1)+'/'+matches.length;
    render();
    view.k=Math.max(view.k,1);
    view.x=canvas.clientWidth/2-(n.x+n.w/2)*view.k;
    view.y=canvas.clientHeight/2-n.y*view.k;
    apply();
    const panel=document.getElementById('panel');
    panel.style.display='block';
    document.getElementById('p-title').textContent=L(n);
    document.getElementById('p-desc').textContent=D(n);
    const a=document.getElementById('p-link');
    if(LK(n)){a.href=LK(n);a.style.display='inline-block'}
    else a.style.display='none';
  }
  input.addEventListener('keydown',e=>{
    if(e.key==='Enter'){e.preventDefault();locate()}
    if(e.key==='Escape'){input.value='';lastQuery='';located=null;
      count.textContent='';render();input.blur()}
  });
  input.addEventListener('input',()=>{lastQuery='';idx=-1});
})();

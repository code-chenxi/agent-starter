let uid=0;
function prep(n,d){n.id=uid++;n.depth=d;(n.children||[]).forEach(c=>prep(c,d+1))}
prep(DATA,0);prep(WEEK,0);
const GAP=72,ROWPAD=12,FONT='"JetBrains Mono","Noto Sans SC","PingFang SC","Microsoft YaHei",ui-monospace,monospace';
const world=document.getElementById('world'),nodesEl=document.getElementById('nodes'),edgesEl=document.getElementById('edges'),canvas=document.getElementById('canvas');
let view={x:40,y:20,k:1},selected=null,mode='big',stageIdx=0,ROOT=DATA;
const mctx=document.createElement('canvas').getContext('2d');
function measure(n){const rd=n.depth-(n._base||0);const fs=rd===0?16:rd===1?14:rd>=3?12:13;
mctx.font=(rd===0?'700 ':rd===1?'600 ':'')+fs+'px '+FONT;
const tw=mctx.measureText(n.label).width;
const padX=rd===0?40:rd===1?28:rd>=3?20:24;
const extra=(n.color?15:0)+(n.children?25:0)+(n.star?72:0)+(n.done?56:0);
n.w=Math.min(rd===0?400:340,Math.ceil(tw+padX+extra+10));
const inner=Math.max(40,n.w-padX-extra-10);
const lines=Math.max(1,Math.ceil(tw/inner));
const padY=rd===0?28:rd===1?20:rd>=3?12:16;
n.h=Math.ceil(lines*fs*1.35+padY)}
function measureTree(root){(function go(n){n._base=root.depth;measure(n);(n.children||[]).forEach(go)})(root)}
measureTree(DATA);DATA.children.forEach(measureTree);measureTree(WEEK);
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
el.innerHTML=(n.color?`<span class="dot" style="background:${n.color}"></span>`:'')+
`<span class="label">${n.label.replace(/&/g,'&amp;').replace(/</g,'&lt;')}</span>`+(n.star?'<span class="req-badge">'+MM[mlang].required+'</span>':'')+(n.done?'<span class="done">✅ 已学</span>':'')+
(n.children?`<span class="toggle">${n.open?'−':'+'}</span>`:'');
el.onclick=e=>{if(e.target.classList.contains('toggle')){n.open=!n.open;render();return}select(n)};
nodesEl.appendChild(el)}
apply()}
function select(n){selected=n;document.getElementById('panel').style.display='block';
document.getElementById('p-title').textContent=n.label+(n.star?' · '+MM[mlang].required:'');
document.getElementById('p-desc').textContent=n.desc||(n.star?'12 周计划必学项，点开看详细版材料。':'点开看详细版材料与示例。');
const a=document.getElementById('p-link');if(n.link){a.href=n.link;a.style.display='inline-block'}else a.style.display='none';render()}
function apply(){world.style.transform=`translate(${view.x}px,${view.y}px) scale(${view.k})`}
function fit(){const{vis}=layout();const w=canvas.clientWidth,h=canvas.clientHeight;
const minX=Math.min(...vis.map(n=>n.x)),maxX=Math.max(...vis.map(n=>n.x+n.w));
const minY=Math.min(...vis.map(n=>n.y-n.h/2)),maxY=Math.max(...vis.map(n=>n.y+n.h/2));
view.k=Math.min(1.3,(w-64)/Math.max(maxX-minX,1),(h-48)/Math.max(maxY-minY,1));
view.x=(w-(maxX-minX)*view.k)/2-minX*view.k;
view.y=(h-(maxY-minY)*view.k)/2-minY*view.k;apply()}
function setOpen(root,maxRel){(function go(n){n.open=(n.depth-root.depth)<maxRel;(n.children||[]).forEach(go)})(root)}
function switchView(next,stage){
mode=next;if(stage!==undefined)stageIdx=stage;selected=null;
document.getElementById('panel').style.display='none';
document.querySelectorAll('.view-tab').forEach(b=>b.classList.toggle('active',b.dataset.view===mode));
document.getElementById('stage-sep').hidden=mode!=='stage';
document.getElementById('stage-tabs').hidden=mode!=='stage';
document.querySelectorAll('.stage-tab').forEach((b,i)=>b.classList.toggle('active',i===stageIdx));
if(mode==='big'){ROOT=DATA;setOpen(ROOT,3)}
else if(mode==='stage'){ROOT=DATA.children[stageIdx];setOpen(ROOT,2)}
else{ROOT=WEEK;setOpen(ROOT,2)}
COLX=columns(ROOT);render();
if(mode==='big')fit();else initialView()}
const stageTabs=document.getElementById('stage-tabs');
DATA.children.forEach((st,i)=>{const b=document.createElement('button');b.className='stage-tab';b.dataset.stage=i;
b.textContent='阶段 '+i;b.onclick=()=>switchView('stage',i);stageTabs.appendChild(b)});
document.querySelectorAll('.view-tab').forEach(b=>b.onclick=()=>switchView(b.dataset.view));
function initialView(){const{vis}=layout();const w=canvas.clientWidth,h=canvas.clientHeight;
const contentW=Math.max(...vis.map(n=>n.x+n.w));
view.k=Math.max(.62,Math.min(1.3,(w-64)/contentW));
view.x=contentW*view.k<=w-32?(w-contentW*view.k)/2:16;
view.y=h/2-ROOT.y*view.k;apply()}
let drag=null;const pointers=new Map();let pinch=null;
canvas.onpointerdown=e=>{if(e.target.closest('.node')&&pointers.size===0)return;
pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
canvas.setPointerCapture(e.pointerId);
if(pointers.size===2){const[a,b]=[...pointers.values()];
pinch={d:Math.hypot(a.x-b.x,a.y-b.y),k:view.k,
cx:(a.x+b.x)/2,cy:(a.y+b.y)/2-104,vx:view.x,vy:view.y};drag=null;return}
drag={x:e.clientX-view.x,y:e.clientY-view.y};canvas.classList.add('dragging')};
canvas.onpointermove=e=>{if(pointers.has(e.pointerId))
pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
if(pinch&&pointers.size===2){const[a,b]=[...pointers.values()];
const nk=Math.min(2.2,Math.max(.12,pinch.k*Math.hypot(a.x-b.x,a.y-b.y)/pinch.d));
view.x=pinch.cx-(pinch.cx-pinch.vx)*(nk/pinch.k);
view.y=pinch.cy-(pinch.cy-pinch.vy)*(nk/pinch.k);view.k=nk;scheduleApply();return}
if(drag){view.x=e.clientX-drag.x;view.y=e.clientY-drag.y;apply()}};
const endPointer=e=>{pointers.delete(e.pointerId);
if(pointers.size<2)pinch=null;
if(pointers.size===0){drag=null;canvas.classList.remove('dragging')}};
canvas.onpointerup=endPointer;canvas.onpointercancel=endPointer;
canvas.onwheel=e=>{e.preventDefault();const f=e.deltaY<0?1.1:0.9;const nk=Math.min(2.2,Math.max(.12,view.k*f));
const cy=e.clientY-104;view.x=e.clientX-(e.clientX-view.x)*(nk/view.k);view.y=cy-(cy-view.y)*(nk/view.k);view.k=nk;apply()},{passive:false};
document.getElementById('expand').onclick=()=>{(function o(n){n.open=true;(n.children||[]).forEach(o)})(ROOT);render();fit()};
document.getElementById('collapse').onclick=()=>{switchView(mode,stageIdx)};
document.getElementById('fit').onclick=fit;
document.getElementById('theme').onclick=e=>{const h=document.documentElement;const dark=h.dataset.theme!=='dark';h.dataset.theme=dark?'dark':'light';e.target.textContent=dark?MM[mlang].light:MM[mlang].dark};
const MM={zh:{expand:'展开全部',collapse:'收起',fit:'适应屏幕',dark:'深色',light:'浅色',sub:'思维导图 · 阶段 0–4 · 必学为 12 周计划必学项',required:'必学',hint:'拖动画布 · 滚轮缩放 · 点 + 展开子知识点 · 点节点看说明',open:'打开对应文档',notes:'学习笔记',board:'项目看板',code:'代码运行区',mindmap:'学习思维导图',arch:'架构',repo:'仓库',badge:'学习台',searchPh:'搜清单、知识点、文档…（ / ）',views:['大思维导图','阶段思维导图','按周思维导图'],stage:'阶段 '},
en:{expand:'Expand all',collapse:'Collapse',fit:'Fit screen',dark:'Dark',light:'Light',sub:'Mindmap · Stages 0–4 · Required = 12-week must-learn',required:'Required',hint:'Drag to pan · scroll to zoom · click + for sub-topics · click a node for details',open:'Open document',notes:'Notes',board:'Project board',code:'Code playground',mindmap:'Mindmap',arch:'Architecture',repo:'Repository',badge:'Learning hub',searchPh:'Search checklist, topics, docs… ( / )',views:['Full mindmap','By stage','By week'],stage:'Stage '}};
let mlang=localStorage.getItem('workbench-lang')==='en'?'en':'zh';
function applyMlang(){const d=MM[mlang];document.getElementById('expand').textContent=d.expand;
document.getElementById('collapse').textContent=d.collapse;document.getElementById('fit').textContent=d.fit;
document.querySelector('#tabs .sub').textContent=d.sub;document.querySelectorAll('.req-badge').forEach(b=>b.textContent=d.required);document.getElementById('nav-mindmap').textContent=d.mindmap;document.getElementById('nav-arch').textContent=d.arch;document.getElementById('nav-repo').textContent=d.repo;document.getElementById('badge').textContent=d.badge;document.getElementById('site-search').placeholder=d.searchPh;document.querySelector('.hint').textContent=d.hint;
document.getElementById('p-link').textContent=d.open;document.getElementById('notes').textContent=d.notes;document.getElementById('board').textContent=d.board;document.getElementById('nav-code').textContent=d.code;document.dispatchEvent(new Event('workbench-lang'));
document.querySelectorAll('.view-tab').forEach((b,i)=>b.textContent=d.views[i]);
document.querySelectorAll('.stage-tab').forEach((b,i)=>b.textContent=d.stage+i);
document.getElementById('lang-toggle').textContent=mlang==='en'?'中文':'EN';
document.getElementById('theme').textContent=document.documentElement.dataset.theme==='dark'?d.light:d.dark}
document.getElementById('lang-toggle').onclick=()=>{mlang=mlang==='en'?'zh':'en';localStorage.setItem('workbench-lang',mlang);applyMlang()};
applyMlang();
switchView('big');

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
// (key "stage:token") drive the done badge on checklist nodes.
try{const overrides=JSON.parse(localStorage.getItem(
'workbench-checklist')||'{}');
(function walk(n){if(n&&typeof n==='object'){
if('done' in n&&n.link){const m=String(n.link).match(/stage(\d)/);
const token=String(n.label||'').split(/\s+/)[0];
if(m&&token){const key=m[1]+':'+token;
if(key in overrides)n.done=!!overrides[key];}}
(n.children||[]).forEach(walk)}})(DATA);
measureTree(DATA);DATA.children.forEach(measureTree);render();
}catch(e){}

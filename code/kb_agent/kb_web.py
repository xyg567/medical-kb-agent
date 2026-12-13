# -*- coding: utf-8 -*-
"""kb_web.py — 知识库网页(Flask):上传 PDF + 分类问答 + 页码溯源 + 多轮

启动: python kb_web.py  →  http://127.0.0.1:5001
接口:
    GET  /              聊天页
    POST /ask           {"question","history"} → {"answer","intent","sources","rewritten","refused"}
    POST /upload        multipart file → 解析入库(增量)
    GET  /page/<src>/<n>  渲染原 PDF 页 PNG(证据溯源)
    GET  /stats         语料统计
"""
import os
import sys
import time
import re
import json
import uuid

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(ROOT, '..', '..'))
sys.path.insert(0, ROOT)
import kb_rag  # noqa: E402
import memory  # noqa: E402

from flask import Flask, request, jsonify, send_from_directory, Response  # noqa: E402

app = Flask(__name__, static_folder='web_assets', static_url_path='/static')

PDF_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'pdf')
PAGEIMG_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'pageimg')
os.makedirs(PAGEIMG_DIR, exist_ok=True)

MODEL = kb_rag.load_model()
COLLECTION = kb_rag.get_collection()
RETRIEVER = kb_rag.Retriever(MODEL, COLLECTION)

# 领域标签:给每个来源文档归一个病种/领域,前端徽章和后续多领域扩展都用它
DOMAIN_RULES = [
    ('乳腺影像', '乳腺影像'),
    ('乳腺癌', '乳腺癌'),
    ('肺癌', '肺癌'),
    ('鼻咽癌', '鼻咽癌'),
    ('高血压', '高血压'),
    ('心脏', '心血管'),
    ('冠心病', '心血管'),
    ('肝癌', '肝癌'),
]


def domain_of(source):
    for key, name in DOMAIN_RULES:
        if key in str(source):
            return name
    return '其他'


def run_llm():
    cfg = kb_rag.load_config(os.path.join(ROOT, '..', 'week1_demo'))
    return kb_rag.OpenAICompatLLM(cfg) if cfg.configured else None


LLM = run_llm()
CFG = kb_rag.load_config(os.path.join(ROOT, '..', 'week1_demo'))

INDEX_HTML = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>医疗知识库 · 智能问答</title><style>
:root{--bg:#0f172a;--card:#1e293b;--line:#334155;--accent:#38bdf8;--txt:#e2e8f0;--mut:#94a3b8}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,'Microsoft YaHei',sans-serif;background:var(--bg);color:var(--txt);height:100vh;display:flex;flex-direction:column}
header{padding:14px 22px;background:var(--card);border-bottom:1px solid var(--line);display:flex;align-items:center;gap:12px}
header h1{font-size:17px;margin:0;font-weight:600}
header .badge{font-size:12px;color:var(--accent);background:#0e2a3d;padding:3px 10px;border-radius:20px}
#chat{flex:1;overflow-y:auto;padding:22px;display:flex;flex-direction:column;gap:14px}
.msg{max-width:82%;padding:12px 16px;border-radius:14px;line-height:1.65;white-space:pre-wrap;font-size:15px;animation:fade .2s}
.msg.user{align-self:flex-end;background:#2563eb;color:#fff;border-bottom-right-radius:4px}
.msg.bot{align-self:flex-start;background:var(--card);border:1px solid var(--line);border-bottom-left-radius:4px}
.msg .intent{display:inline-block;font-size:11px;color:var(--accent);margin-bottom:6px}
.srcs{margin-top:10px;display:flex;flex-wrap:wrap;gap:6px}
.src{font-size:12px;color:var(--accent);cursor:pointer;border:1px solid var(--line);border-radius:8px;padding:3px 9px;background:#0b1220}
.src:hover{background:#12233b}
.spin{display:inline-block;width:14px;height:14px;border:2px solid var(--line);border-top-color:var(--accent);border-radius:50%;animation:rot .7s linear infinite;margin-right:8px;vertical-align:-2px}
@keyframes rot{to{transform:rotate(360deg)}}@keyframes fade{from{opacity:0;transform:translateY(4px)}}
footer{padding:12px 22px;background:var(--card);border-top:1px solid var(--line);display:flex;gap:10px}
#q{flex:1;padding:12px 16px;font-size:15px;border:1px solid var(--line);border-radius:10px;background:#0b1220;color:var(--txt);outline:none}
#q:focus{border-color:var(--accent)}
button{padding:12px 20px;background:var(--accent);color:#06121f;border:0;border-radius:10px;cursor:pointer;font-size:15px;font-weight:600}
button.ghost{background:transparent;color:var(--mut);border:1px solid var(--line)}
b{color:#7dd3fc}
.kg{margin-bottom:8px;padding:8px 12px;background:#0e2a3d;border-left:3px solid #f59e0b;border-radius:6px;font-size:13px;color:#fcd34d}
.kg b{color:#fcd34d}
#hero{max-width:760px;margin:0 auto;padding:36px 22px 8px;text-align:center}
#hero .t1{font-size:22px;font-weight:700;margin-bottom:8px}
#hero .t2{font-size:13px;color:var(--mut);margin-bottom:16px}
.caps{display:flex;justify-content:center;flex-wrap:wrap;gap:8px;margin-bottom:22px}
.cap{font-size:12px;color:var(--accent);border:1px solid var(--line);border-radius:20px;padding:4px 12px;background:#0b1220}
.exs{font-size:13px;color:var(--mut)}
.ex{display:inline-block;margin:6px 4px;padding:8px 14px;font-size:13px;background:var(--card);border:1px solid var(--line);border-radius:20px;color:var(--txt);cursor:pointer}
.ex:hover{border-color:var(--accent);color:var(--accent)}
#upbtn{background:transparent;border:1px solid var(--line);border-radius:10px;padding:12px 16px;cursor:pointer;color:var(--txt);font-size:16px}
.modal{position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:9}
.modal img{max-width:92vw;max-height:92vh;border-radius:8px;background:#fff}
.modal.open{display:flex}
#toast{position:fixed;top:14px;left:50%;transform:translateX(-50%);background:#065f46;color:#d1fae5;padding:8px 16px;border-radius:8px;font-size:13px;display:none;z-index:10}
.msg .meta{font-size:11px;color:#94a3b8;margin-bottom:6px}
.msg .meta b{color:#38bdf8}
.msg .meta .ai{color:#a7f3d0}
.cursor{display:inline-block;width:7px;height:14px;background:#38bdf8;vertical-align:-2px;margin-left:2px;animation:blink 1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
sup.c{color:#7dd3fc;font-size:10px;padding:0 1px}
.domains{display:flex;justify-content:center;gap:6px;flex-wrap:wrap;margin:8px 0 18px}
.dom{font-size:11px;color:#cbd5e1;background:#111c30;border:1px solid #334155;border-radius:999px;padding:3px 10px}
#aiTag{font-size:11px;color:#a7f3d0;background:#052e24;padding:3px 9px;border-radius:20px}
.copy{float:right;font-size:11px;color:#94a3b8;cursor:pointer}
.copy:hover{color:#38bdf8}
/* 会话历史侧栏 */
.app{flex:1;display:flex;min-height:0}
#side{width:216px;flex:0 0 216px;border-right:1px solid var(--line);background:#0c1526;display:flex;flex-direction:column;min-height:0}
#side .sh{padding:12px 12px 8px;display:flex;align-items:center;gap:8px}
#side .sh span{font-size:12px;color:var(--mut);letter-spacing:.04em}
#newBtn{margin-left:auto;font-size:12px;padding:5px 10px;border-radius:8px;border:1px solid var(--line);background:#12233b;color:var(--accent);cursor:pointer}
#newBtn:hover{background:#17304f}
#sessList{flex:1;overflow-y:auto;padding:4px 8px 12px}
.sess{position:relative;padding:9px 26px 9px 10px;border-radius:9px;cursor:pointer;border:1px solid transparent;margin-bottom:4px}
.sess:hover{background:#12233b}
.sess.on{background:#132c47;border-color:#1e4a72}
.sess .t{font-size:12.5px;color:var(--txt);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sess .m{font-size:10.5px;color:#64748b;margin-top:2px}
.sess .del{position:absolute;right:6px;top:9px;font-size:12px;color:#475569;display:none}
.sess:hover .del{display:block}
.sess .del:hover{color:#f87171}
#main{flex:1;display:flex;flex-direction:column;min-width:0}
@media(max-width:860px){
 #side{position:fixed;left:0;top:0;bottom:0;z-index:30;width:250px;flex:0 0 250px;
       transform:translateX(-101%);transition:transform .22s ease;box-shadow:0 0 24px rgba(0,0,0,.5)}
 #side.open{transform:none}
 #menuBtn{display:inline-block}
 #mask{position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:29;display:none}
 #mask.on{display:block}
 .cover{flex-direction:column}
 header{padding:10px 12px;gap:8px}
 header h1{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 header .badge{display:none}
 #aiTag{display:none}
 header .ghost{padding:6px 9px;font-size:12px;white-space:nowrap;flex:0 0 auto}
 footer{padding:8px 10px;gap:6px}
 footer button{padding:10px 10px;font-size:12px;white-space:nowrap}
 #q{padding:10px 12px;font-size:13px;min-width:0}
 .msg{max-width:100%}
 #hero{padding:22px 14px 6px}
 #hero .t1{font-size:18px}
}
#menuBtn{display:none;background:transparent;border:1px solid var(--line);border-radius:8px;color:var(--txt);padding:6px 10px;cursor:pointer;font-size:14px}
/* 回答卡片化 */
.msg.bot .concl{font-size:15px;line-height:1.7;font-weight:600;color:#f1f5f9;
 padding-left:10px;border-left:3px solid var(--accent);margin-bottom:10px}
.msg.bot .pts{line-height:1.75}
.msg.bot .evh{font-size:10.5px;color:#64748b;letter-spacing:.08em;margin:12px 0 6px}
.msg.bot .evh:before{content:"— "}
.cover{display:flex;gap:10px;justify-content:center;margin:4px auto 16px;max-width:680px;text-align:left}
.cover .col{flex:1;background:#0b1220;border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.cover .h{font-size:11.5px;font-weight:600;margin-bottom:6px}
.cover .ok{color:#6ee7b7}.cover .no{color:#fca5a5}
.cover .it{font-size:11.5px;color:#cbd5e1;line-height:1.7}
/* 拒答卡 */
.msg.bot.refuse{border-left:3px solid #f87171;background:#1b1114}
.msg.bot.refuse .meta b{color:#fca5a5}
.rc{display:inline-block;font-size:10.5px;color:#fecaca;background:#3b1414;border:1px solid #7f1d1d;border-radius:6px;padding:1px 7px;margin-left:6px}
/* 引用浮层 */
#tip{position:fixed;z-index:20;max-width:360px;background:#0b1220;border:1px solid #334155;border-radius:10px;padding:10px 12px;font-size:12px;line-height:1.65;color:#e2e8f0;box-shadow:0 8px 24px rgba(0,0,0,.5);display:none}
#tip .h{color:#38bdf8;font-size:11px;margin-bottom:4px}
#tip .x{color:#94a3b8}
sup.c{cursor:pointer}
sup.c:hover{color:#fff;background:#1d4ed8;border-radius:3px}
/* 证据缩略图 */
.thumbs{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}
.thumbs img{width:58px;height:80px;object-fit:cover;border-radius:4px;border:1px solid var(--line);cursor:zoom-in;opacity:.85;background:#fff}
.thumbs img:hover{opacity:1;border-color:var(--accent)}
/* 侧栏语料分布 */
#viz{padding:10px 12px 14px;border-top:1px solid var(--line)}
.vt{font-size:11px;color:#64748b;margin-bottom:8px;letter-spacing:.03em}
.vb{display:flex;align-items:center;gap:6px;font-size:10.5px;color:#94a3b8;margin:5px 0}
.vb span{flex:0 0 50px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vb i{height:6px;background:linear-gradient(90deg,#1d4ed8,#38bdf8);border-radius:3px;min-width:4px}
.vb em{font-style:normal;color:#64748b;margin-left:auto}
</style></head><body>
<header><button id="menuBtn" onclick="openSide()">☰</button><h1>🏥 医疗知识库 · 智能问答</h1><span class="badge" id="stat">加载中…</span><span id="aiTag">AI 检测中…</span>
<button class="ghost" onclick="wipe()" style="margin-left:auto">新对话</button></header>
<div class="app">
<aside id="side">
 <div class="sh"><span>历史会话</span><button id="newBtn" onclick="wipe()">+ 新对话</button></div>
 <div id="sessList"></div>
 <div id="viz"></div>
</aside>
<div id="mask" onclick="closeSide()"></div>
<div id="main">
<div id="hero">
 <div class="t1">👋 你好，我是医疗知识库助手</div>
 <div class="t2" id="heroStat">正在加载语料统计…</div>
 <div class="domains" id="domains"></div>
 <div class="cover" id="cover">
  <div class="col"><div class="h ok">✓ 可以问</div><div class="it" id="canList">指南原文、分期分级、治疗方案、检查与随访</div></div>
  <div class="col"><div class="h no">✕ 不能答</div><div class="it" id="cannotList">未收录病种、个体化用药、预后预测、统计推断</div></div>
 </div>
 <div class="caps"><span class="cap">🧠 图谱+检索 双引擎</span><span class="cap">📄 页码级溯源</span><span class="cap">⚡ 流式输出</span><span class="cap">🔁 多轮追问</span><span class="cap">🚫 诚实拒答</span></div>
 <div class="exs">试试直接问：
  <button class="ex" onclick="sendEx('乳腺癌的内分泌治疗')">乳腺癌的内分泌治疗</button>
  <button class="ex" onclick="sendEx('鼻咽癌要做哪些检查')">鼻咽癌要做哪些检查</button>
  <button class="ex" onclick="sendEx('肺癌的靶向治疗')">肺癌的靶向治疗</button>
  <button class="ex" onclick="sendEx('红烧肉怎么做')">红烧肉怎么做(看拒答)</button>
 </div>
</div>
<div id="chat"></div>
</div>
</div>
<footer><input type="file" id="f" accept=".pdf" style="display:none" onchange="up()"/>
<input id="q" list="termList" placeholder="问一句，例如：乳腺癌的内分泌治疗" onkeydown="if(event.key==='Enter')ask()"/>
<datalist id="termList"></datalist>
<button id="upbtn" title="上传 PDF 指南" onclick="document.getElementById('f').click()">📎 上传 PDF</button>
<button id="modeBtn" title="切换回答模式" onclick="toggleMode()">📄 摘录</button>
<button onclick="ask()">发送</button></footer>
<div class="modal" id="m" onclick="this.classList.remove('open')"><img id="mi" src=""></div>
<div id="toast"></div>
<div id="tip"></div>
<script>
let hist=[],busy=false,mode='extractive',t0=0;
/* ---------------- 会话历史（localStorage） ---------------- */
const SKEY='kb_sessions_v1',MAXS=12;
let sessions=[],curId=null;
function loadSessions(){try{sessions=JSON.parse(localStorage.getItem(SKEY)||'[]')||[]}catch(e){sessions=[]}}
function saveSessions(){try{localStorage.setItem(SKEY,JSON.stringify(sessions.slice(0,MAXS)))}catch(e){}}
function curSess(){return sessions.find(s=>s.id===curId)||null}
function newSession(){
 sessions.unshift({id:'s'+Date.now(),title:'新对话',ts:Date.now(),msgs:[]});
 curId=sessions[0].id;sessions=sessions.slice(0,MAXS);saveSessions();renderSessions();
}
function pushMsg(role,html,srcs){
 const s=curSess();if(!s)return;
 const m={role:role,html:html};if(srcs&&srcs.length)m.srcs=srcs;
 s.msgs.push(m);s.ts=Date.now();
 if(role==='user'&&(s.title==='新对话'||!s.title))s.title=(html.replace(/<[^>]+>/g,'')||'新对话').slice(0,18);
 saveSessions();renderSessions();
}
function renderSessions(){
 const box=document.getElementById('sessList');if(!box)return;
 if(!sessions.length){box.innerHTML='<div style="padding:10px;font-size:12px;color:#475569">还没有会话</div>';return}
 box.innerHTML=sessions.map(s=>{
  const d=new Date(s.ts);const hm=('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2);
  return `<div class="sess${s.id===curId?' on':''}" onclick="switchSess('${s.id}')">
    <div class="t">${(s.title||'新对话').replace(/</g,'&lt;')}</div>
    <div class="m">${hm} · ${s.msgs.length?Math.ceil(s.msgs.length/2):0} 轮</div>
    <span class="del" onclick="delSess(event,'${s.id}')">✕</span></div>`}).join('');
}
function switchSess(id){
 const s=sessions.find(x=>x.id===id);if(!s)return;
 curId=id;hist=[];document.getElementById('chat').innerHTML='';
 document.getElementById('hero').style.display=s.msgs.length?'none':'block';
 s.msgs.forEach(m=>{const d=document.createElement('div');d.className='msg '+m.role;d.innerHTML=m.html;
  document.getElementById('chat').appendChild(d);bindCite(d,m.srcs||[])});
 document.getElementById('chat').scrollTop=1e9;renderSessions();
}
function delSess(ev,id){
 ev.stopPropagation();
 sessions=sessions.filter(s=>s.id!==id);
 if(curId===id){newSession();document.getElementById('chat').innerHTML='';
  document.getElementById('hero').style.display='block';}
 saveSessions();renderSessions();
}
loadSessions();
if(!sessions.length)newSession();
else{curId=sessions[0].id;renderSessions();if(sessions[0].msgs.length)switchSess(curId);}

function toggleMode(){mode=mode==='extractive'?'ai':'extractive';
 document.getElementById('modeBtn').textContent=mode==='extractive'?'📄 摘录':'🧠 AI总结';}
function md(t){return t.replace(/^\\s*#{1,6}\\s*(.+)$/gm,'<b>$1</b>').replace(/\\*\\*([^*]+)\\*\\*/g,'<b>$1</b>').replace(/^\\s*[-*]\\s+(.+)$/gm,'• $1')}
function cite(t){return md(t).replace(/\\[(\\d+)\\]/g,'<sup class="c" data-i="$1">[$1]</sup>')}
const RC={OUT_OF_DOMAIN:'域外问题',LOW_CONFIDENCE:'置信不足',NO_EVIDENCE:'无支撑证据',UNSUPPORTED:'超出能力',PSEUDO:'无指南依据',OFF_TOPIC:'无关话题'};
let curSources=[];
function showTip(el,s){
 const tip=document.getElementById('tip');
 tip.innerHTML='<div class="h">《'+shortDoc(s.source)+'》第 '+(s.page||'?')+' 页</div>'+
   '<div>'+((s.preview||'').replace(/</g,'&lt;'))+'…</div>'+
   '<div class="x" style="margin-top:6px">点击查看原页</div>';
 const r=el.getBoundingClientRect();
 tip.style.display='block';
 const w=Math.min(360,tip.offsetWidth), h=tip.offsetHeight;
 tip.style.left=Math.max(8,Math.min(r.left-20,innerWidth-w-16))+'px';
 // 下方空间不足时向上展开，避免被视口裁掉
 const below=innerHeight-r.bottom-12;
 tip.style.top=(below>h? r.bottom+8 : Math.max(8,r.top-h-8))+'px';
}
function hideTip(){document.getElementById('tip').style.display='none'}
function openSide(){document.getElementById('side').classList.add('open');document.getElementById('mask').classList.add('on')}
function closeSide(){document.getElementById('side').classList.remove('open');document.getElementById('mask').classList.remove('on')}
function bindCite(w,srcs){
 curSources=srcs||curSources;
 w.querySelectorAll('sup.c').forEach(el=>{
  const i=parseInt(el.dataset.i)-1;const s=curSources[i];
  if(!s)return;
  el.onmouseenter=()=>showTip(el,s);
  el.onmouseleave=hideTip;
  el.onclick=ev=>{ev.stopPropagation();hideTip();openPage(s.source,s.page)};
 });
}
function shortDoc(s){return (s||'').replace(/_p\\d{3}$/,'').replace(/[\\s（(].*$/,'').replace(/(20\\d{2})?年版?$/,'').slice(0,10)}
function metaLine(m){m=m||{};let s='意图:<b>'+(m.intent||'?')+'</b>';
 if(m.mode==='ai')s+=' · <span class="ai">AI 生成</span>';
 else if(m.mode==='extractive')s+=' · 原文';
 if(m.refused)s+=' · 拒答';
 if(m.memory&&m.memory.turns)s+=' · 记忆 '+m.memory.turns+' 轮';
 if(m.elapsed!=null)s+=' · '+m.elapsed+'s';
 return '<div class="meta">'+s+'</div>'}
function toast(s){const t=document.getElementById('toast');t.textContent=s;t.style.display='block';setTimeout(()=>t.style.display='none',2600)}
function add(role,html){const d=document.createElement('div');d.className='msg '+role;d.innerHTML=html;
 document.getElementById('chat').appendChild(d);document.getElementById('chat').scrollTop=1e9;return d}
function openPage(src,pg){document.getElementById('mi').src='/page/'+encodeURIComponent(src)+'/'+pg;document.getElementById('m').classList.add('open')}
function sendEx(t){document.getElementById('q').value=t;ask()}
function bodyHtml(text,m){
 if(!text)return '';
 if(m&&m.mode==='extractive')return cite(text);
 const i=text.indexOf('。');
 if(i<0||i>140)return cite(text);
 const c=text.slice(0,i+1),rest=text.slice(i+1).trim();
 return '<div class="concl">'+cite(c)+'</div>'+(rest?'<div class="pts">'+cite(rest)+'</div>':'');
}
function renderBot(w,meta,text,kgans,elapsed){
 const m=Object.assign({},meta||{},{elapsed:elapsed});
 if(meta&&meta.refused){w.classList.add('refuse');
  const rc=RC[meta.reason_code]||'';
  w.innerHTML=(kgans?'<div class="kg"><b>图谱精确检索</b><br>'+md(kgans)+'</div>':'')+
   '<div class="meta">意图:<b>'+(meta.intent||'?')+'</b> · 拒答'+(rc?'<span class="rc">'+rc+'</span>':'')+
   (elapsed?' · '+elapsed+'s':'')+'</div>'+cite(text||'')}
 else{
  w.innerHTML=(kgans?'<div class="kg"><b>图谱精确检索</b><br>'+md(kgans)+'</div>':'')+metaLine(m)+bodyHtml(text||'',m)}
 if(meta&&!meta.refused&&meta.sources&&meta.sources.length){
  const eh=document.createElement('div');eh.className='evh';eh.textContent='证据 · 原文定位';w.appendChild(eh);
  const s=document.createElement('div');s.className='srcs';
  meta.sources.forEach(x=>{const a=document.createElement('span');a.className='src';
   a.textContent='第'+(x.page||'?')+'页 · '+shortDoc(x.source);a.title=x.source;
   a.onclick=()=>openPage(x.source,x.page);s.appendChild(a)});
  w.appendChild(s);
  // 原文页缩略图：让"证据"是可见的图，而不只是一个页码
  const t=document.createElement('div');t.className='thumbs';
  meta.sources.slice(0,4).forEach(x=>{const im=document.createElement('img');
   im.src='/page/'+encodeURIComponent(x.source)+'/'+x.page;im.loading='lazy';
   im.alt='第'+(x.page||'?')+'页 · '+shortDoc(x.source);
   im.title='第'+(x.page||'?')+'页 · '+shortDoc(x.source);
   im.onclick=()=>openPage(x.source,x.page);t.appendChild(im)});
  w.appendChild(t)}
 bindCite(w,(meta&&meta.sources)||[]);
 const c=document.createElement('span');c.className='copy';c.textContent='复制';
 c.onclick=()=>{navigator.clipboard.writeText(text||'');toast('已复制')};w.appendChild(c);
}
async function ask(){if(busy)return;const q=document.getElementById('q').value.trim();if(!q)return;
 document.getElementById('hero').style.display='none';
 const uh=md(q);add('user',uh);pushMsg('user',uh);
 document.getElementById('q').value='';busy=true;t0=Date.now();
 const w=add('bot','<span class="spin"></span>检索中…');
 let txt='',meta=null,kgans=null,memInfo=null;
 try{
  const ctrl=new AbortController();const to=setTimeout(()=>ctrl.abort(),90000);
  const r=await fetch('/ask/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,history:hist,mode:mode}),signal:ctrl.signal});
  clearTimeout(to);
  const reader=r.body.getReader();const dec=new TextDecoder();let buf='';
  while(true){const {done,value}=await reader.read();if(done)break;buf+=dec.decode(value,{stream:true});
   let i;while((i=buf.indexOf('\\n\\n'))>=0){const line=buf.slice(0,i);buf=buf.slice(i+2);
    if(!line.startsWith('data:'))continue;
    let ev;try{ev=JSON.parse(line.slice(5).trim())}catch(e){continue}
    if(ev.type==='kg'){kgans=ev.answer;w.innerHTML='<div class="kg"><b>图谱精确检索</b><br>'+md(kgans)+'</div><span class="spin"></span>指南检索中…'}
    else if(ev.type==='meta'){meta=ev;if(ev.refused)txt=ev.answer||'';
      w.innerHTML=(kgans?'<div class="kg"><b>图谱精确检索</b><br>'+md(kgans)+'</div>':'')+metaLine(ev)+(ev.refused?cite(ev.answer||''):'<span class="spin"></span>生成中…')}
    else if(ev.type==='token'){txt+=ev.content;w.innerHTML=(kgans?'<div class="kg"><b>图谱精确检索</b><br>'+md(kgans)+'</div>':'')+metaLine(meta||{})+cite(txt)+'<span class="cursor"></span>'}
    else if(ev.type==='final'){txt=ev.text;if(ev.memory)memInfo=ev.memory}
   }
  }
  if(!meta&&!txt){w.innerHTML='<span style="color:#f87171">服务无响应，请重试（或先 Ctrl+F5）</span>';busy=false;return}
  if(memInfo&&meta)meta.memory=memInfo;
  renderBot(w,meta,txt,kgans,((Date.now()-t0)/1000).toFixed(1));
  pushMsg('bot',w.innerHTML,(meta&&meta.sources)||[]);
  hist.push({role:'user',content:q},{role:'assistant',content:txt});if(hist.length>6)hist=hist.slice(-6);
 }catch(e){w.innerHTML='<span style="color:#f87171">请求失败：'+(e&&e.name==='AbortError'?'超时，请重试':e)+'</span>'}busy=false}
function wipe(){hist=[];document.getElementById('chat').innerHTML='';document.getElementById('hero').style.display='block';
 fetch('/memory',{method:'DELETE'}).catch(()=>{});
 newSession();toast('已新建会话');}
async function up(){const f=document.getElementById('f');if(!f||!f.files[0])return;
 const fd=new FormData();fd.append('file',f.files[0]);toast('上传解析中…（OCR 可能较久）');
 try{const r=await fetch('/upload',{method:'POST',body:fd});const j=await r.json();
  toast(j.ok?('完成：新增'+j.new_chunks+' 块，库共 '+j.total_chunks+' 块'):('失败：'+(j.error||'?')));refreshStat()}
 catch(e){toast('上传失败：'+e)}}
async function refreshStat(){
 try{
  const j=await(await fetch('/stats')).json();
  document.getElementById('stat').textContent=j.docs+' 块 · '+j.sources+' 份资料';
  try{
   const cv=await(await fetch('/coverage')).json();
   const cl=document.getElementById('canList'),nl=document.getElementById('cannotList');
   if(cl&&cv.can)cl.textContent=cv.can.join('、');
   if(nl&&cv.cannot)nl.textContent=cv.cannot.join('、');
  }catch(e){}
  const h=await(await fetch('/health')).json();
  const tag=document.getElementById('aiTag');
  if(h.llm&&h.llm.configured){tag.textContent='AI: '+h.llm.model;tag.title='大模型已接通，AI 模式可用'}
  else{tag.textContent='AI 未配置';tag.style.color='#fca5a5';tag.style.background='#3b0a0a'}
  const names=Object.keys(j.domains||{});
  const doms=document.getElementById('domains');
  if(doms&&names.length){doms.innerHTML=names.map(k=>'<span class="dom">'+k+' · '+j.domains[k]+' 块</span>').join('')}
  const vz=document.getElementById('viz');
  if(vz&&j.domains){
   const ent=Object.entries(j.domains).sort((a,b)=>b[1]-a[1]);
   const max=Math.max(1,...ent.map(e=>e[1]));
   vz.innerHTML='<div class="vt">语料分布</div>'+ent.map(([k,v])=>
     '<div class="vb"><span title="'+k+'">'+k+'</span><i style="width:'+Math.max(6,Math.round(v/max*88))+'%"></i><em>'+v+'</em></div>').join('');
  }
  loadTerms();
  const hs=document.getElementById('heroStat');
  if(hs){hs.textContent='已收录 '+j.sources+' 份资料、'+j.docs+' 个可溯源片段'+(names.length?'，覆盖 '+names.join(' / '):'')+'；支持上传新 PDF（文字版秒解析，扫描版自动 OCR）'}
 }catch(e){}}
async function loadTerms(){
 try{
  if(window.__termsLoaded)return; window.__termsLoaded=true;
  const t=await(await fetch('/terms')).json();
  const dl=document.getElementById('termList'); if(!dl)return;
  const all=[].concat(t.drug||[],t.exam||[],t.disease||[],t.therapy||[]);
  dl.innerHTML=all.slice(0,300).map(x=>'<option value="'+x.replace(/"/g,'&quot;')+'">').join('');
 }catch(e){}
}
refreshStat();
// 拖拽 PDF 到页面即上传
document.addEventListener('dragover',e=>{e.preventDefault()});
document.addEventListener('drop',e=>{e.preventDefault();
 const f=e.dataTransfer.files&&e.dataTransfer.files[0];
 if(f&&f.name.toLowerCase().endsWith('.pdf')){const dt=new DataTransfer();dt.items.add(f);
  const inp=document.getElementById('f');inp.files=dt.files;up();}
 else if(f){toast('只支持 PDF 文件')}});
</script></body></html>"""


@app.route('/')
def index():
    return INDEX_HTML


@app.route('/stats')
def stats():
    docs = {re.sub(r'_p\d{3}$', '', m['source']) for m in RETRIEVER.metas}
    domains = {}
    for m in RETRIEVER.metas:
        d = domain_of(m['source'])
        domains[d] = domains.get(d, 0) + 1
    return jsonify({'docs': len(RETRIEVER.docs), 'sources': len(docs), 'domains': domains})


@app.route('/health')
def health():
    cfg = CFG
    return jsonify({
        'ok': True,
        'llm': {'configured': bool(cfg.configured), 'model': cfg.model,
                'base_url': cfg.base_url, 'temperature': cfg.temperature},
        'chunks': COLLECTION.count(),
    })


@app.route('/coverage')
def coverage():
    """覆盖矩阵：能答什么、不能答什么，前端直接渲染。"""
    cover = kb_rag.coverage_summary()
    cover['domains'] = {}
    for m in RETRIEVER.metas:
        d = domain_of(m['source'])
        cover['domains'][d] = cover['domains'].get(d, 0) + 1
    return jsonify(cover)


TERMS_PATH = os.path.join(PROJ, 'data', 'terms.json')
_TERMS = {}


def load_terms():
    global _TERMS
    if _TERMS:
        return _TERMS
    try:
        with open(TERMS_PATH, encoding='utf-8') as fh:
            _TERMS = json.load(fh)
    except Exception:
        _TERMS = {}
    return _TERMS


@app.route('/terms')
def terms_api():
    """术语索引：默认返回全部（供输入框补全），带 q 时做前缀/包含过滤。"""
    data = load_terms()
    q = str(request.args.get('q') or '').strip()
    if not q:
        return jsonify(data)
    out = {}
    for kind, items in data.items():
        hit = [t for t in items if q in t]
        if hit:
            out[kind] = hit[:10]
    return jsonify(out)


@app.route('/ask', methods=['POST'])
def ask():
    data = request.get_json(force=True)
    question = str(data.get('question', '')).strip()[:500]
    history = data.get('history') or []
    if not question:
        return jsonify({'error': 'EMPTY_QUESTION'}), 400
    t0 = time.time()
    r = kb_rag.answer_with_history(MODEL, LLM, question, history, RETRIEVER)
    r['ms'] = int((time.time() - t0) * 1000)
    return jsonify(r)


@app.route('/ask/stream', methods=['POST'])
def ask_stream():
    data = request.get_json(force=True)
    question = str(data.get('question', '')).strip()[:500]
    history = data.get('history') or []
    sid = str(data.get('sid') or request.cookies.get('sid') or '').strip()[:64] or uuid.uuid4().hex[:16]
    if not question:
        return jsonify({'error': 'EMPTY_QUESTION'}), 400
    mode = data.get('mode') or 'extractive'
    if mode not in ('extractive', 'ai'):
        mode = 'extractive'
    # 三层记忆：取出该会话的上下文（长期关注 + 中期摘要 + 最近原话）
    mem = memory.load(PROJ, sid)
    ctx = memory.summary_block(mem)
    # 摘录模式纯检索,绝不调大模型(零等待);只有 AI 模式才做追问改写
    q = kb_rag.rewrite(MODEL, LLM, question, history) if (mode == 'ai' and history) else question
    kg = kb_rag.kg_ask(q)

    def gen():
        answer_parts = []
        refused = False
        try:
            if kg:
                yield 'data: ' + json.dumps({"type": "kg", "answer": kg["answer"]},
                                            ensure_ascii=False) + '\n\n'
            for evt in kb_rag.answer_stream(MODEL, CFG, q, RETRIEVER, mode=mode,
                                            context=ctx,
                                            memory_topics=list(mem.get("topics", {}))):
                obj = json.loads(evt)
                if obj.get("type") == "meta":
                    refused = bool(obj.get("refused"))
                    if refused:
                        answer_parts.append(obj.get("answer") or "")
                elif obj.get("type") in ("token", "final"):
                    answer_parts.append(obj.get("text") or obj.get("content") or "")
                if obj.get("type") == "final":
                    memory.add_turn(mem, "user", question)
                    memory.add_turn(mem, "assistant", obj.get("text") or "")
                    memory.bump_topics(mem, question)
                    # 中期记忆：累积到上限时把早期对话压成摘要
                    if memory.should_summarize(mem) and LLM is not None:
                        try:
                            sp = memory.build_summary_prompt(mem)
                            if sp:
                                rep = LLM.complete([{"role": "user", "content": sp}], tools=[])
                                memory.after_summary(mem, rep.get("content") or "")
                        except Exception:
                            pass
                    memory.save(PROJ, sid, mem)
                    obj["memory"] = {"turns": len(mem["turns"]),
                                     "has_summary": bool(mem.get("summary")),
                                     "topics": list(mem.get("topics", {}))[:4]}
                    evt = json.dumps(obj, ensure_ascii=False)
                yield 'data: ' + evt + '\n\n'
        except Exception as e:
            yield 'data: ' + json.dumps({"type": "token", "content": f"\n[流式异常:{e}]"},
                                        ensure_ascii=False) + '\n\n'
            yield 'data: ' + json.dumps({"type": "done"}, ensure_ascii=False) + '\n\n'
        finally:
            if refused and answer_parts:
                memory.add_turn(mem, "user", question)
                memory.add_turn(mem, "assistant", "".join(answer_parts))
                memory.bump_topics(mem, question)
                memory.save(PROJ, sid, mem)

    resp = Response(gen(), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
    resp.set_cookie('sid', sid, max_age=60 * 60 * 24 * 30)
    return resp


@app.route('/memory', methods=['GET', 'DELETE'])
def memory_current():
    """当前会话（浏览器 cookie 里的 sid）的记忆概览 / 清空。"""
    sid = str(request.cookies.get('sid') or '').strip()[:64]
    if not sid:
        return jsonify({'turns': 0, 'summary': '', 'topics': {}, 'context': ''})
    if request.method == 'DELETE':
        memory.clear(PROJ, sid)
        return jsonify({'ok': True, 'cleared': True})
    mem = memory.load(PROJ, sid)
    return jsonify({
        'sid': sid,
        'turns': len(mem.get('turns', [])),
        'summary': mem.get('summary', ''),
        'topics': mem.get('topics', {}),
        'context': memory.summary_block(mem),
    })


@app.route('/memory/<sid>', methods=['GET', 'DELETE'])
def memory_api(sid):
    if request.method == 'DELETE':
        memory.clear(PROJ, sid)
        return jsonify({'ok': True, 'cleared': True})
    mem = memory.load(PROJ, sid)
    return jsonify({
        'sid': sid,
        'turns': len(mem.get('turns', [])),
        'summary': mem.get('summary', ''),
        'topics': mem.get('topics', {}),
        'context': memory.summary_block(mem),
    })


@app.route('/page/<path:source>/<int:page>')
def page_img(source, page):
    import pymupdf
    stem = re.sub(r'_p\d{3}$', '', source)
    pdf = os.path.join(PDF_DIR, stem + '.pdf')
    if not os.path.exists(pdf):
        return jsonify({'error': 'PDF 未找到'}), 404
    img_name = f"{stem}_p{page:03d}.png"
    img_path = os.path.join(PAGEIMG_DIR, img_name)
    if not os.path.exists(img_path):
        d = pymupdf.open(pdf)
        if page < 1 or page > d.page_count:
            d.close()
            return jsonify({'error': '页码越界'}), 404
        pix = d[page - 1].get_pixmap(matrix=pymupdf.Matrix(1.4, 1.4))
        pix.save(img_path)
        d.close()
    return send_from_directory(PAGEIMG_DIR, img_name)


@app.route('/upload', methods=['POST'])
def upload():
    f = request.files.get('file')
    if not f or not f.filename.lower().endswith('.pdf'):
        return jsonify({'ok': False, 'error': '需要 PDF 文件'}), 400
    pdf_dir = os.path.join(ROOT, '..', '..', 'corpus', 'pdf')
    os.makedirs(pdf_dir, exist_ok=True)
    dst = os.path.join(pdf_dir, os.path.basename(f.filename))
    f.save(dst)
    import pymupdf
    d = pymupdf.open(dst)
    head = sum(len(d[i].get_text().strip()) for i in range(min(5, d.page_count)))
    scanned = head / min(5, max(1, d.page_count)) < 200
    d.close()
    if scanned:
        from ocr_pdf import ocr_pdf
        ocr_pdf(os.path.basename(dst))
    else:
        from extract_pdfs import extract_one
        extract_one(dst)
    stem = os.path.splitext(os.path.basename(f.filename))[0]
    n = kb_rag.add_source(MODEL, COLLECTION, stem)
    global RETRIEVER
    RETRIEVER = kb_rag.Retriever(MODEL, COLLECTION)  # 重建检索器(BM25/文档表随库更新)
    return jsonify({'ok': True, 'new_chunks': n, 'total_chunks': COLLECTION.count()})


if __name__ == '__main__':
    print(f"语料块数: {COLLECTION.count()}")
    app.run(host='127.0.0.1', port=5001, debug=False)

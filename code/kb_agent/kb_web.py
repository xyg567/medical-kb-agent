# -*- coding: utf-8 -*-
"""kb_web.py — 第三周知识库网页(Flask:上传 PDF + 分类问答 + 页码溯源)

启动: python kb_web.py  →  http://127.0.0.1:5001
接口:
    GET  /            聊天页
    POST /ask         {"question":"..."}  →  {"answer","intent","sources","refused"}
    POST /upload      multipart 字段 file  → 保存到 corpus\pdf 并重新入库
"""
import os
import sys
import time
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import kb_rag  # noqa: E402  核心引擎(模型/分类/检索/回答全在这)

from flask import Flask, request, jsonify, send_from_directory  # noqa: E402

app = Flask(__name__, static_folder='web_assets', static_url_path='/static')

PDF_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'pdf')
PAGEIMG_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'pageimg')
os.makedirs(PAGEIMG_DIR, exist_ok=True)

# 启动时加载一次模型与集合(重,只做一次)
MODEL = kb_rag.load_model()
COLLECTION = kb_rag.get_collection()


def run_llm():
    cfg = kb_rag.load_config(os.path.join(ROOT, '..', 'week1_demo'))
    return kb_rag.OpenAICompatLLM(cfg) if cfg.configured else None


LLM = run_llm()

INDEX_HTML = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>医疗知识库问答</title><style>
body{font-family:system-ui,'Microsoft YaHei',sans-serif;max-width:760px;margin:40px auto;padding:0 16px;color:#1f2937}
h1{font-size:20px} .box{display:flex;gap:8px;margin:16px 0}
input{flex:1;padding:10px;font-size:15px;border:1px solid #d1d5db;border-radius:8px}
button{padding:10px 18px;background:#2563eb;color:#fff;border:0;border-radius:8px;cursor:pointer;font-size:15px}
#ans{white-space:pre-wrap;line-height:1.7;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:16px;min-height:80px}
#meta{font-size:12px;color:#6b7280;margin-top:8px}
.src{font-size:12px;color:#2563eb;margin:2px 0}
.up{margin:20px 0;padding:12px;border:1px dashed #cbd5e1;border-radius:8px;font-size:13px}
</style></head><body>
<h1>医疗知识库问答 · 页码级溯源</h1>
<div class="box"><input id="q" placeholder="问一句,例如:乳腺癌的内分泌治疗" />
<button onclick="ask()">提问</button></div>
<div id="ans">(答案区)</div><div id="meta"></div>
<div class="up">上传新 PDF(自动解析入库):
<input type="file" id="f" accept=".pdf" /><button onclick="up()">上传</button>
<span id="upstat"></span></div>
<script>
let hist=[];
async function ask(){
 const q=document.getElementById('q').value;if(!q)return;
 document.getElementById('ans').textContent='检索中...';
 const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q,history:hist})});
 const j=await r.json();
 document.getElementById('ans').textContent=j.answer;
 document.getElementById('meta').innerHTML='意图:'+j.intent+(j.refused?' · 拒答':'')+
   (j.rewritten&&j.rewritten!==q?' · 已改写:'+j.rewritten:'')+
   '<br>'+(j.sources||[]).map(s=>'<div class="src">↳ <a href="/page/'+encodeURIComponent(s.source)+'/'+s.page+'" target="_blank">第'+(s.page||'?')+'页</a> '+s.chunk_id+'</div>').join('');
 hist.push({role:'user',content:q},{role:'assistant',content:j.answer});
 if(hist.length>6)hist=hist.slice(-6);
 document.getElementById('q').value='';
}
async function up(){
 const f=document.getElementById('f').files[0];if(!f)return;
 const fd=new FormData();fd.append('file',f);
 document.getElementById('upstat').textContent='上传解析中(OCR 可能较久)...';
 const r=await fetch('/upload',{method:'POST',body:fd});const j=await r.json();
 document.getElementById('upstat').textContent=j.ok?('完成:'+j.pages+'页,库共'+j.total_chunks+'块'):('失败:'+j.error);
}
</script></body></html>"""


@app.route('/')
def index():
    return INDEX_HTML


@app.route('/ask', methods=['POST'])
def ask():
    data = request.get_json(force=True)
    question = str(data.get('question', '')).strip()[:500]
    history = data.get('history') or []
    if not question:
        return jsonify({'error': 'EMPTY_QUESTION'}), 400
    t0 = time.time()
    r = kb_rag.answer_with_history(MODEL, LLM, question, history, COLLECTION)
    r['ms'] = int((time.time() - t0) * 1000)
    return jsonify(r)


@app.route('/page/<path:source>/<int:page>')
def page_img(source, page):
    """按引用渲染原 PDF 页为 PNG——证据溯源的'可点开亲眼验证'。"""
    import pymupdf
    stem = re.sub(r'_p\d{3}$', '', source)
    pdf = os.path.join(PDF_DIR, stem + '.pdf')
    if not os.path.exists(pdf):
        return jsonify({'error': 'PDF 未找到', 'stem': stem}), 404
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
    # 文字型直接提取;扫描型走 OCR
    import pymupdf
    d = pymupdf.open(dst)
    head = sum(len(d[i].get_text().strip()) for i in range(min(5, d.page_count)))
    d.close()
    if head / min(5, max(1, d.page_count if hasattr(d, 'page_count') else 5)) < 200:
        # 扫描型:OCR 单份(慢,同步)
        kb_rag.sys.argv = ['ocr']
        from ocr_pdf import ocr_pdf
        ocr_pdf(os.path.basename(dst))
    else:
        from extract_pdfs import extract_one
        extract_one(dst)
    # 重新入库(增量:只编新文档,不重编全库)
    stem = os.path.splitext(os.path.basename(f.filename))[0]
    n = kb_rag.add_source(MODEL, COLLECTION, stem)
    return jsonify({'ok': True, 'pages': '已解析', 'new_chunks': n, 'total_chunks': COLLECTION.count()})


if __name__ == '__main__':
    print(f"语料块数: {COLLECTION.count()}")
    app.run(host='127.0.0.1', port=5001, debug=False)

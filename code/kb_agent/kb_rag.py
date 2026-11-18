# -*- coding: utf-8 -*-
"""kb_rag.py — 第三周知识库引擎 v2(Chroma 向量库 + 意图分类 + 页码溯源 + 拒答)

数据流:
    corpus\text\*.txt(每页一个文件,文件名带页码)
      → 切块(chunk_id = 文件名#块号,文件名含页码 → 溯源到页)
      → bge 编码 → 存入 Chroma(metadata: source / page / chunk_id)
   提问 → 意图分类(6 类,示例句余弦) → Chroma 检索 top_k
      → 最高分 < 阈值 → 拒答;否则拼 prompt(含意图提示)→ 大模型 → 带 [编号] 回答

用法:
    python kb_rag.py ingest                 # 建库(幂等:先清再灌)
    python kb_rag.py "乳腺癌的内分泌治疗"    # 问答
"""
import os
import sys
import re
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
CORPUS_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'text')
CHROMA_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'chroma')
sys.path.insert(0, os.path.join(ROOT, '..', 'week1_demo'))

# 本机系统 Temp 拒绝访问(ENV.md 坑3),Chroma 的 Rust SQLite 要写 journal,必须强制指到项目内
os.environ['TMP'] = os.path.join(ROOT, '..', '..', 'env', 'tmp')
os.environ['TEMP'] = os.path.join(ROOT, '..', '..', 'env', 'tmp')

from agent.config import load_config          # noqa: E402
from agent.llm import OpenAICompatLLM         # noqa: E402

# HuggingFace 缓存与镜像(权限坑 + 墙,修过的)
os.environ.setdefault('HF_HOME', os.path.join(ROOT, '..', '..', 'env', 'hf-cache'))
os.environ.setdefault('HF_ENDPOINT', 'https://hf-mirror.com')

CHUNK_SIZE = 160
CHUNK_OVERLAP = 30
TOP_K = 5
MIN_SCORE = 0.40      # 相似度低于它 = 语料里没有,要拒答
INTENT_FLOOR = 0.45   # 分类置信低于它 = 开放问题,走通用检索(不硬塞意图)
COLLECTION = 'medkb'

# 意图分类:每类 3 句示例(零训练成本,靠余弦相似度)
INTENTS = {
    '症状':    ['乳腺癌的症状有哪些', '鼻咽癌有什么临床表现', '肺癌早期症状'],
    '治疗':    ['乳腺癌怎么治疗', '鼻咽癌的治疗方案', '肺癌的靶向治疗'],
    '药物':    ['曲妥珠单抗是什么药', '内分泌治疗用什么药', '肺癌化疗药物'],
    '检查':    ['乳腺超声怎么做', 'BI-RADS分级是什么意思', '鼻咽癌要做哪些检查'],
    '预防随访': ['乳腺癌术后多久复查', '肺癌的筛查建议', '鼻咽癌的随访'],
    '概念':    ['什么是三阴性乳腺癌', 'HER2阳性是什么意思', '什么是淋巴结转移'],
}

PROMPT = """你是医学科研助手。只依据下面编号的资料段落回答问题,并在引用处标注 [编号]。
资料里没有的内容,直接回答"资料未提及",禁止编造。
当前问题类型:{intent},请侧重这类信息组织回答。

资料:
{passages}

问题:{question}
回答:"""

REWRITE_PROMPT = """把用户的追问改写成独立的完整问题(把省略的主语、指代补全)。
对话历史:
{history}

用户追问: {question}
改写后问题:"""


def load_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("BAAI/bge-small-zh-v1.5")


def chunk_page(text, source, page):
    """一页文本切成若干块。chunk_id = 文件名#块号(文件名本身含页码)。"""
    text = re.sub(r'\s+', '', text)
    step = CHUNK_SIZE - CHUNK_OVERLAP
    out = []
    for i in range(0, len(text), step):
        seg = text[i:i + CHUNK_SIZE]
        if len(seg) < 20:
            continue
        cid = f"{source}#{i // step}"
        out.append((cid, seg))
        if i + CHUNK_SIZE >= len(text):
            break
    return out


def get_collection():
    import chromadb
    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def ingest(model=None):
    """把 corpus\text 全部页切块编码,清空后重建 Chroma 集合。"""
    import chromadb
    model = model or load_model()
    pages = sorted(f for f in os.listdir(CORPUS_DIR) if f.endswith('.txt'))
    docs, metas, ids, embs = [], [], [], []
    for fname in pages:
        source = fname[:-4]  # 去掉 .txt,保留"文件名_p页码"
        m = re.match(r'(.+)_p(\d{3})$', source)
        page = int(m.group(2)) if m else None
        text = open(os.path.join(CORPUS_DIR, fname), encoding='utf-8').read()
        for cid, seg in chunk_page(text, source, page):
            docs.append(seg)
            metas.append({"source": source, "page": page, "chunk_id": cid})
            ids.append(cid)
            embs.append(None)  # 下面统一编码,先占位
    print(f"切块完成:共 {len(docs)} 块,开始编码...", flush=True)
    vecs = model.encode(docs, normalize_embeddings=True, show_progress_bar=True).tolist()

    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    col = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    # 分批入库,避免单次请求过大
    B = 1000
    for i in range(0, len(docs), B):
        col.add(ids=ids[i:i + B], documents=docs[i:i + B],
                metadatas=metas[i:i + B], embeddings=vecs[i:i + B])
    print(f"入库完成:{len(docs)} 块 → {CHROMA_DIR}", flush=True)
    return len(docs)


def add_source(model, collection, stem):
    """增量入库:只切分编码某一份文档(文件名前缀)的页面,追加到现有集合。
    上传新 PDF 后用它,不用重编全库。"""
    pages = sorted(f for f in os.listdir(CORPUS_DIR)
                   if f.startswith(stem) and f.endswith('.txt'))
    docs, metas, ids = [], [], []
    for fname in pages:
        source = fname[:-4]
        m = re.match(r'(.+)_p(\d{3})$', source)
        page = int(m.group(2)) if m else None
        text = open(os.path.join(CORPUS_DIR, fname), encoding='utf-8').read()
        for cid, seg in chunk_page(text, source, page):
            docs.append(seg)
            metas.append({"source": source, "page": page, "chunk_id": cid})
            ids.append(cid)
    if not docs:
        return 0
    vecs = model.encode(docs, normalize_embeddings=True).tolist()
    collection.add(ids=ids, documents=docs, metadatas=metas, embeddings=vecs)
    print(f"增量入库:{stem} → {len(docs)} 块", flush=True)
    return len(docs)


def classify(model, question):
    """6 类意图里挑最像的一类。返回 (intent, score)。置信低于 INTENT_FLOOR 归开放问题。"""
    examples = [(label, ex) for label, exs in INTENTS.items() for ex in exs]
    vecs = model.encode([question] + [e for _, e in examples], normalize_embeddings=True)
    q = vecs[0]
    best_label, best_score = '概念', 0.0
    for label, exs in INTENTS.items():
        idxs = [j + 1 for j, (l, _) in enumerate(examples) if l == label]
        score = max(float(q @ vecs[j]) for j in idxs)
        if score > best_score:
            best_score, best_label = score, label
    if best_score < INTENT_FLOOR:
        return '开放问题', round(best_score, 3)
    return best_label, round(best_score, 3)


def _bigrams(s):
    """中文二字词集合,用于"问题与检索块是否有共同词"的词面校验。"""
    s = re.sub(r'[^\u4e00-\u9fffA-Za-z0-9]', '', s)
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) >= 2 else set()


def answer(model, llm, question, collection):
    intent, intent_score = classify(model, question)
    q_vec = model.encode([question], normalize_embeddings=True)[0].tolist()
    res = collection.query(query_embeddings=[q_vec], n_results=TOP_K,
                           include=["documents", "metadatas", "distances"])
    docs = res["documents"][0]
    metas = res["metadatas"][0]
    dists = res["distances"][0]
    top_score = 1 - dists[0]  # cosine 距离 → 相似度

    # 词面校验:问题里没有任何一个"二字词"出现在检索块里 → 说明答不了,直接拒
    q_bigrams = _bigrams(question)
    overlap = sum(1 for d in docs if q_bigrams & _bigrams(d))
    if top_score < MIN_SCORE or overlap == 0:
        reason = (f"最高相似度 {top_score:.2f} 低于阈值 {MIN_SCORE}"
                  if top_score < MIN_SCORE else "检索到的段落与问题无共同词")
        return {"answer": f"资料未提及({reason}。\n"
                          f"本知识库覆盖:乳腺癌/肺癌/鼻咽癌指南、BI-RADS 图谱。",
                "intent": intent, "intent_score": intent_score, "refused": True, "sources": []}
    passages = "\n".join(
        f"[{i+1}] (第{m.get('page')}页) {d}" for i, (d, m) in enumerate(zip(docs, metas))
    )
    prompt = PROMPT.format(intent=intent, passages=passages, question=question)
    reply = llm.complete([{"role": "user", "content": prompt}], tools=[])
    sources = [{"chunk_id": m["chunk_id"], "source": m["source"], "page": m.get("page")} for m in metas]
    return {"answer": reply.get("content", ""), "intent": intent,
            "intent_score": round(intent_score, 3), "refused": False, "sources": sources}


def rewrite(model, llm, question, history):
    """把追问改写成独立完整问题(补全省略的主语/指代)。无历史或离线则原样返回。"""
    if not history or llm is None:
        return question
    hist = "\n".join(f"{h.get('role', '')}: {h.get('content', '')}" for h in history[-6:])
    prompt = REWRITE_PROMPT.format(history=hist, question=question)
    reply = llm.complete([{"role": "user", "content": prompt}], tools=[])
    out = (reply.get("content") or "").strip()
    return out or question


def answer_with_history(model, llm, question, history, collection):
    """多轮入口:先改写,再走单轮 answer。返回结果里附带 rewritten 字段便于调试。"""
    q = rewrite(model, llm, question, history)
    r = answer(model, llm, q, collection)
    r["rewritten"] = q
    return r


def main():
    model = load_model()
    if len(sys.argv) > 1 and sys.argv[1] == 'ingest':
        ingest(model)
        return
    question = sys.argv[1] if len(sys.argv) > 1 else "乳腺癌的内分泌治疗"
    col = get_collection()
    print(f"[1/4] 语料 {col.count()} 块")
    intent, iscore = classify(model, question)
    print(f"[2/4] 意图:{intent}(置信 {iscore:.3f})")
    print("[3/4] 检索...")
    cfg = load_config(os.path.join(ROOT, '..', 'week1_demo'))
    llm = OpenAICompatLLM(cfg) if cfg.configured else None
    r = answer(model, llm, question, col)
    print(f"[4/4] 回答(拒答={r['refused']}):")
    print("\n=== 回答 ===")
    print(r["answer"])
    if r["sources"]:
        print("\n=== 出处 ===")
        for s in r["sources"]:
            print(f"  第{s['page']}页  {s['chunk_id']}")


if __name__ == '__main__':
    main()

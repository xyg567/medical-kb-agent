# -*- coding: utf-8 -*-
"""kb_rag.py — 知识库引擎 v3(混合检索:向量+BM25 融合、意图分类、页码溯源、拒答、多轮)

数据流:
    corpus\text\*.txt(每页一个文件,文件名带页码)
      → 切块(chunk_id = 文件名#块号,文件名含页码 → 溯源到页)
      → bge 编码 → Chroma(向量) + 内存 BM25(关键词) 双索引
   提问 → 意图分类(6 类) → 混合检索(向量 cosine + BM25 双路 → RRF 融合)
      → 词面校验/相似度阈值 → 拒答或拼 prompt → 大模型 → 带 [编号] 回答

用法:
    python kb_rag.py ingest                 # 建库
    python kb_rag.py "乳腺癌的内分泌治疗"    # 问答
"""
import os
import sys
import re
import math
import json
import time
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
CORPUS_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'text')
CHROMA_DIR = os.path.join(ROOT, '..', '..', 'corpus', 'chroma')
sys.path.insert(0, os.path.join(ROOT, '..', 'week1_demo'))

# 本机系统 Temp 拒绝访问(ENV.md 坑3),Chroma 的 Rust SQLite 要写 journal,必须强制指到项目内
os.environ['TMP'] = os.path.join(ROOT, '..', '..', 'env', 'tmp')
os.environ['TEMP'] = os.path.join(ROOT, '..', '..', 'env', 'tmp')

from agent.config import load_config          # noqa: E402
from agent.llm import OpenAICompatLLM         # noqa: E402

os.environ['HF_HOME'] = os.path.join(ROOT, '..', '..', 'env', 'hf-cache')  # 强制覆盖,系统默认指向损坏的 D:\opencode\cache
os.environ.setdefault('HF_ENDPOINT', 'https://hf-mirror.com')

CHUNK_SIZE = 160
CHUNK_OVERLAP = 30
TOP_K = 5
MIN_SCORE = 0.40      # 向量相似度低于它 → 拒答
INTENT_FLOOR = 0.45   # 分类置信低于它 → 开放问题
COLLECTION = 'medkb'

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
回答要简洁:先给结论,再用要点列出关键信息,总字数控制在 300 字以内。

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
    text = re.sub(r'\s+', '', text)
    step = CHUNK_SIZE - CHUNK_OVERLAP
    out = []
    for i in range(0, len(text), step):
        seg = text[i:i + CHUNK_SIZE]
        if len(seg) < 20:
            continue
        out.append((f"{source}#{i // step}", seg))
        if i + CHUNK_SIZE >= len(text):
            break
    return out


def get_collection():
    import chromadb
    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def ingest(model=None):
    import chromadb
    model = model or load_model()
    pages = sorted(f for f in os.listdir(CORPUS_DIR) if f.endswith('.txt'))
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
    print(f"切块完成:共 {len(docs)} 块,开始编码...", flush=True)
    vecs = model.encode(docs, normalize_embeddings=True, show_progress_bar=True).tolist()

    os.makedirs(CHROMA_DIR, exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    col = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    B = 1000
    for i in range(0, len(docs), B):
        col.add(ids=ids[i:i + B], documents=docs[i:i + B],
                metadatas=metas[i:i + B], embeddings=vecs[i:i + B])
    print(f"入库完成:{len(docs)} 块 → {CHROMA_DIR}", flush=True)
    return len(docs)


def add_source(model, collection, stem):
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
    s = re.sub(r'[^\u4e00-\u9fffA-Za-z0-9]', '', s)
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) >= 2 else set()


def _bigram_counts(s):
    s = re.sub(r'[^\u4e00-\u9fffA-Za-z0-9]', '', s)
    cnt = {}
    for i in range(len(s) - 1):
        g = s[i:i + 2]
        cnt[g] = cnt.get(g, 0) + 1
    return cnt


class BM25Index:
    """中文 BM25(二字词作 token,零依赖)。关键词检索一路。"""
    def __init__(self, docs):
        self.docs = docs
        self.N = len(docs)
        self.doc_counts = []
        self.df = {}
        for d in docs:
            cnt = _bigram_counts(d)
            self.doc_counts.append(cnt)
            for g in cnt:
                self.df[g] = self.df.get(g, 0) + 1
        self.avgdl = sum(len(d) for d in docs) / max(self.N, 1)
        self.k1, self.b = 1.5, 0.75

    def _idf(self, g):
        return math.log((self.N - self.df[g] + 0.5) / (self.df[g] + 0.5) + 1)

    def score(self, query, i):
        cnt = self.doc_counts[i]
        dl = len(self.docs[i])
        s = 0.0
        for g in _bigram_counts(query):
            if g in self.df:
                tf = cnt.get(g, 0)
                s += self._idf(g) * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
        return s


class Retriever:
    """双路检索器:向量(Chroma)+ 关键词(BM25),RRF 融合。"""
    def __init__(self, model, collection):
        self.model = model
        self.col = collection
        data = collection.get(include=["documents", "metadatas"])
        self.docs = data["documents"]
        self.metas = data["metadatas"]
        self.id_to_idx = {m["chunk_id"]: i for i, m in enumerate(self.metas)}
        self.bm25 = BM25Index(self.docs)

    def retrieve(self, question, top_k=TOP_K, hybrid=True):
        q_vec = self.model.encode([question], normalize_embeddings=True)[0].tolist()
        vr = self.col.query(query_embeddings=[q_vec], n_results=top_k * 3,
                            include=["metadatas", "distances"])
        v_metas = vr["metadatas"][0]
        v_dists = vr["distances"][0]
        top_sim = 1 - v_dists[0] if v_dists else 0.0

        if not hybrid:
            return ([self.docs[self.id_to_idx[m["chunk_id"]]] for m in v_metas[:top_k]],
                    v_metas[:top_k], top_sim)

        bm = sorted(((self.bm25.score(question, i), i) for i in range(len(self.docs))),
                    key=lambda x: -x[0])[:top_k * 3]
        rrf = {}
        for rank, m in enumerate(v_metas):
            idx = self.id_to_idx.get(m["chunk_id"])
            if idx is not None:
                rrf[idx] = rrf.get(idx, 0) + 1 / (60 + rank + 1)
        for rank, (_, i) in enumerate(bm):
            rrf[i] = rrf.get(i, 0) + 1 / (60 + rank + 1)
        order = sorted(rrf.items(), key=lambda x: -x[1])[:top_k]
        docs = [self.docs[i] for i, _ in order]
        metas = [self.metas[i] for i, _ in order]
        return docs, metas, top_sim


def prepare(model, question, retriever):
    """分类 + 检索 + 拒答判定 + 拼 prompt(不调大模型)。answer 与 answer_stream 共用。"""
    intent, intent_score = classify(model, question)
    docs, metas, top_sim = retriever.retrieve(question, TOP_K)

    q_bigrams = _bigrams(question)
    overlap = sum(1 for d in docs if q_bigrams & _bigrams(d))
    if top_sim < MIN_SCORE or overlap == 0:
        reason = (f"最高相似度 {top_sim:.2f} 低于阈值 {MIN_SCORE}"
                  if top_sim < MIN_SCORE else "检索到的段落与问题无共同词")
        return {"refused": True,
                "answer": f"资料未提及({reason}。\n本知识库覆盖:乳腺癌/肺癌/鼻咽癌指南、BI-RADS 图谱。",
                "intent": intent, "intent_score": round(intent_score, 3), "sources": []}
    passages = "\n".join(
        f"[{i+1}] (第{m.get('page')}页) {d}" for i, (d, m) in enumerate(zip(docs, metas))
    )
    prompt = PROMPT.format(intent=intent, passages=passages, question=question)
    sources = [{"chunk_id": m["chunk_id"], "source": m["source"], "page": m.get("page")} for m in metas]
    return {"refused": False, "prompt": prompt, "intent": intent,
            "intent_score": round(intent_score, 3), "sources": sources, "docs": docs}


def extractive_answer(model, question, retriever):
    """摘录模式:不用大模型,直接返回检索到的原文段落 + 页码出处。零成本、零内存、绝不编造。"""
    p = prepare(model, question, retriever)
    if p["refused"]:
        return {"answer": p["answer"], "intent": p["intent"], "intent_score": p["intent_score"],
                "refused": True, "sources": []}
    lines = []
    for i, (doc, src) in enumerate(zip(p["docs"], p["sources"]), 1):
        stem = src["source"].rsplit("_p", 1)[0]
        lines.append(f"[{i}]《{stem}》第 {src['page']} 页:\n    {doc[:220]}")
    answer = "依据知识库检索到以下原文(点下方页码可核对原件):\n\n" + "\n\n".join(lines)
    return {"answer": answer, "intent": p["intent"], "intent_score": p["intent_score"],
            "refused": False, "sources": p["sources"]}


def answer(model, llm, question, retriever):
    p = prepare(model, question, retriever)
    if p["refused"]:
        return {"answer": p["answer"], "intent": p["intent"],
                "intent_score": p["intent_score"], "refused": True, "sources": []}
    reply = llm.complete([{"role": "user", "content": p["prompt"]}], tools=[])
    return {"answer": reply.get("content", ""), "intent": p["intent"],
            "intent_score": p["intent_score"], "refused": False, "sources": p["sources"]}


OLLAMA_BASE = "http://127.0.0.1:11434"
OLLAMA_MODEL = "deepseek-r1:7b"


def _ollama_available(timeout=2):
    import socket
    s = socket.socket()
    s.settimeout(timeout)
    try:
        return s.connect_ex(("127.0.0.1", 11434)) == 0
    finally:
        s.close()


def stream_complete_ollama(messages, model=None):
    """本地 Ollama 原生 /api/chat 流式。思考型模型只 yield content,跳过 thinking。"""
    body = {"model": model or OLLAMA_MODEL, "messages": messages, "stream": True,
            "options": {"num_predict": 800, "temperature": 0.3}}
    req = urllib.request.Request(OLLAMA_BASE + "/api/chat",
                                 data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    resp = urllib.request.urlopen(req, timeout=600)
    for raw in resp:
        line = raw.decode("utf-8", errors="ignore").strip()
        if not line:
            continue
        try:
            j = json.loads(line)
        except Exception:
            continue
        msg = j.get("message") or {}
        delta = msg.get("content") or ""
        if delta:
            yield delta
        if j.get("done"):
            break


def stream_complete(cfg, messages):
    """优先云端(智谱 glm-4-flash 免费),失败再回落本地 Ollama。"""
    got = False
    try:
        for tok in stream_complete_cloud(cfg, messages):
            got = True
            yield tok
    except Exception:
        if got:
            return
    if got:
        return
    if _ollama_available():
        for tok in stream_complete_ollama(messages):
            yield tok


def stream_complete_cloud(cfg, messages):
    """OpenAI 兼容接口的流式调用,逐段 yield 增量文本。"""
    body = {"model": cfg.model, "messages": messages, "stream": True, "temperature": 0.2}
    req = urllib.request.Request(
        cfg.base_url + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {cfg.api_key}",
                 "User-Agent": "med-kb/1.0",
                 "Accept": "application/json",
                 "x-opencode-session": getattr(cfg, "session_id", "") or "med-agent-default"},
        method="POST",
    )
    resp = None
    last = None
    for attempt in range(3):
        try:
            resp = urllib.request.urlopen(req, timeout=cfg.timeout)
            break
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise
    if resp is None:
        raise last
    for raw in resp:
        line = raw.decode("utf-8", errors="ignore").strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        try:
            chunk = json.loads(data)
            delta = chunk["choices"][0]["delta"].get("content")
            if delta:
                yield delta
        except Exception:
            continue


def answer_stream(model, cfg, question, retriever, mode="extractive"):
    """流式回答。mode=extractive:摘录模式(无模型);mode=ai:大模型生成。"""
    if mode == "extractive":
        r = extractive_answer(model, question, retriever)
        yield json.dumps({"type": "meta", "intent": r["intent"], "refused": r["refused"],
                          "sources": r["sources"]}, ensure_ascii=False)
        txt = r["answer"]
        if r["refused"]:
            yield json.dumps({"type": "token", "content": txt}, ensure_ascii=False)
        else:
            for i in range(0, len(txt), 14):
                yield json.dumps({"type": "token", "content": txt[i:i + 14]}, ensure_ascii=False)
        yield json.dumps({"type": "done"}, ensure_ascii=False)
        return
    p = prepare(model, question, retriever)
    if p["refused"]:
        yield json.dumps({"type": "meta", "intent": p["intent"], "refused": True,
                          "sources": [], "answer": p["answer"]}, ensure_ascii=False)
        return
    yield json.dumps({"type": "meta", "intent": p["intent"], "refused": False,
                      "sources": p["sources"]}, ensure_ascii=False)
    for tok in stream_complete(cfg, [{"role": "user", "content": p["prompt"]}]):
        yield json.dumps({"type": "token", "content": tok}, ensure_ascii=False)
    yield json.dumps({"type": "done"}, ensure_ascii=False)


KG_WEB = 'http://127.0.0.1:5000/ask'


def _kg_available(timeout=1):
    import socket
    s = socket.socket()
    s.settimeout(timeout)
    try:
        return s.connect_ex(("127.0.0.1", 5000)) == 0
    finally:
        s.close()


def kg_ask(question, timeout=4):
    """图谱精确检索(结构化事实)。命中返回 {'answer','source':'kg'},否则 None。"""
    if not _kg_available():
        return None
    try:
        req = urllib.request.Request(KG_WEB,
                                     data=json.dumps({"question": question}).encode('utf-8'),
                                     headers={"Content-Type": "application/json"}, method="POST")
        resp = urllib.request.urlopen(req, timeout=timeout)
        j = json.loads(resp.read().decode('utf-8'))
        if j.get('matched') and j.get('answer'):
            return {'answer': j['answer'], 'source': 'kg'}
    except Exception:
        pass
    return None


_llm_cooldown_until = 0.0


def rewrite(model, llm, question, history):
    """追问改写。任何失败(限流/超时/离线)都退回原问题,并进入冷却期,绝不阻塞主流程。"""
    global _llm_cooldown_until
    if not history or llm is None:
        return question
    if time.time() < _llm_cooldown_until:
        return question
    try:
        hist = "\n".join(f"{h.get('role', '')}: {h.get('content', '')}" for h in history[-6:])
        prompt = REWRITE_PROMPT.format(history=hist, question=question)
        reply = llm.complete([{"role": "user", "content": prompt}], tools=[])
        out = (reply.get("content") or "").strip()
        return out or question
    except Exception:
        _llm_cooldown_until = time.time() + 120  # 2分钟内不再尝试(限流/离线)
        return question


def answer_with_history(model, llm, question, history, retriever):
    q = rewrite(model, llm, question, history)
    r = answer(model, llm, q, retriever)
    r["rewritten"] = q
    return r


def main():
    model = load_model()
    if len(sys.argv) > 1 and sys.argv[1] == 'ingest':
        ingest(model)
        return
    question = sys.argv[1] if len(sys.argv) > 1 else "乳腺癌的内分泌治疗"
    ret = Retriever(model, get_collection())
    print(f"[1/4] 语料 {len(ret.docs)} 块")
    intent, iscore = classify(model, question)
    print(f"[2/4] 意图:{intent}(置信 {iscore:.3f})")
    print("[3/4] 混合检索...")
    cfg = load_config(os.path.join(ROOT, '..', 'week1_demo'))
    llm = OpenAICompatLLM(cfg) if cfg.configured else None
    r = answer(model, llm, question, ret)
    print(f"[4/4] 回答(拒答={r['refused']}):")
    print("\n=== 回答 ===")
    print(r["answer"])
    if r["sources"]:
        print("\n=== 出处 ===")
        for s in r["sources"]:
            print(f"  第{s['page']}页  {s['chunk_id']}")


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
r"""kb_rag.py — 知识库引擎 v3(混合检索:向量+BM25 融合、意图分类、页码溯源、拒答、多轮)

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

# ---------------------------------------------------------------- 领域闸门
# 库内覆盖的病种/文档主题（正向词表）：命中即放行
LIB_TERMS = [
    '乳腺癌', '乳腺', 'BI-RADS', '乳腺影像', '钼靶', '乳腺超声', '浸润性', '原位癌',
    '肺癌', '肺结节', '非小细胞', '小细胞肺癌', 'EGFR', 'ALK',
    '鼻咽癌', '鼻咽', 'NPC',
]
# 邻近病种（同为肿瘤但本库没有）：单独归类，拒答理由更准确
NEARBY_TERMS = {
    '甲状腺癌': '甲状腺癌', '胃癌': '胃癌', '结直肠癌': '结直肠癌', '肠癌': '结直肠癌',
    '食管癌': '食管癌', '宫颈癌': '宫颈癌', '卵巢癌': '卵巢癌', '子宫内膜癌': '子宫内膜癌',
    '前列腺癌': '前列腺癌', '膀胱癌': '膀胱癌', '肾癌': '肾癌', '胰腺癌': '胰腺癌',
    '肝癌': '肝癌', '淋巴瘤': '淋巴瘤', '白血病': '白血病', '骨髓瘤': '骨髓瘤',
    '黑色素瘤': '黑色素瘤', '骨肉瘤': '骨肉瘤', '胶质瘤': '脑肿瘤', '脑瘤': '脑肿瘤',
    '喉癌': '喉癌', '口腔癌': '口腔癌', '皮肤癌': '皮肤癌', '胆囊癌': '胆囊癌',
}
# 明确的疾病实体（强负向）：即使会话里有主题，出现别的病名也要拒
DISEASE_TERMS = {
    '糖尿病': '糖尿病', '高血压': '高血压', '冠心病': '心血管', '心梗': '心血管',
    '心肌梗死': '心血管', '心律失常': '心血管', '心衰': '心血管', '肥胖症': '肥胖',
    '感冒': '上呼吸道感染', '流感': '上呼吸道感染', '哮喘': '呼吸系统', '慢阻肺': '呼吸系统',
    '肺结核': '结核', '肺炎': '呼吸系统', '胃炎': '消化系统', '胃溃疡': '消化系统',
    '肝硬化': '肝病', '肝炎': '肝病', '阑尾炎': '外科', '痔疮': '肛肠', '肠炎': '消化系统',
    '脑梗': '神经系统', '中风': '神经系统', '偏头痛': '神经系统', '癫痫': '神经系统',
    '帕金森': '神经系统', '阿尔茨海默': '神经系统', '抑郁': '精神心理',
    '骨折': '骨科', '骨质疏松': '骨科', '关节炎': '骨科', '颈椎病': '骨科',
    '痛风': '代谢', '甲亢': '内分泌', '甲减': '内分泌', '肾病': '肾脏', '肾结石': '泌尿',
    '尿路感染': '泌尿', '前列腺增生': '泌尿', '脱发': '皮肤科', '湿疹': '皮肤科',
    '痤疮': '皮肤科', '银屑病': '皮肤科', '红斑狼疮': '风湿免疫', '类风湿': '风湿免疫',
    '贫血': '血液', '过敏性鼻炎': '耳鼻喉', '近视': '眼科', '白内障': '眼科',
    '龋齿': '口腔科', '牙周炎': '口腔科',
}
# 器官/指标/症状（弱负向）：肿瘤语境里也会出现，会话有主题时应当放行
WEAK_TERMS = {
    '血糖': '糖尿病', '血压': '高血压', '心脏': '心血管', '血脂': '血脂异常',
    '发热': '发热', '咳嗽': '呼吸系统', '便秘': '消化系统', '失眠': '睡眠',
    '腰椎': '骨科', '血栓': '血栓', '肝功': '肝功能', '肾功': '肾功能',
}
# 兼容旧调用：合并视图（仅用于展示/日志）
OUT_TERMS = {**DISEASE_TERMS, **WEAK_TERMS}
# 伪科学/夸大宣传：拒答时额外提示"无指南依据"
PSEUDO_TERMS = ['碱性水', '排毒', '防癌食物', '抗癌神药', '偏方', '秘方', '保健品治',
                '饿死癌细胞', '酸碱体质', '量子', '磁疗', '艾灸治好', '刮痧治好']
# 超出系统能力（不是知识问题，是功能边界）
CAPABILITY_TERMS = ['算一下生存', '做统计', '统计检验', '帮我算', '预测能活', '能活多久',
                    '开个处方', '开药', '调药', '换药', '剂量怎么调', '做一个随访计划']
# 与病种无关的日常话题：词面直接拒
OFF_TOPIC = ['天气', '红烧肉', '怎么做菜', '股票', '彩票', '写诗', '编程题', '翻译', '旅游']

GATE_LOW_SIM = 0.55   # 闸门放行后的兜底：向量仍低于此值且无正向词 → 拒


def domain_gate(question, memory_topics=None):
    """检索前的领域闸门：先判断题在不在库的覆盖范围内。

    比"检索完再看相似度"更省事，也更不容易被语义偶然命中的块带偏。
    多轮追问（如"那副作用呢"）没有病种词时，用会话里长期关注的主题兜底，
    避免把正常的追问误判成库外。

    返回 (放行?, 拒答原因, 命中的词, 理由码)。
    理由码：OUT_OF_DOMAIN / NO_EVIDENCE / UNSUPPORTED / OFF_TOPIC / PSEUDO
    """
    q = question or ''
    lib_hit = next((t for t in LIB_TERMS if t in q), None)
    if lib_hit:
        return True, '', lib_hit, ''

    for t in OFF_TOPIC:
        if t in q:
            return False, f'问题主题「{t}」不在本库覆盖范围内', t, 'OFF_TOPIC'

    pseudo = next((t for t in PSEUDO_TERMS if t in q), None)
    if pseudo:
        return False, f'「{pseudo}」属于没有指南依据的说法，本库不能据此回答', pseudo, 'PSEUDO'

    cap = next((t for t in CAPABILITY_TERMS if t in q), None)
    if cap:
        return False, ('涉及个体化诊疗或统计计算，超出本系统当前能力'
                       '（本系统只做指南原文检索与解释）'), cap, 'UNSUPPORTED'

    near = next((t for t in NEARBY_TERMS if t in q), None)
    if near:
        return False, f'问题涉及「{NEARBY_TERMS[near]}」，本库未收录该病种的指南', near, 'OUT_OF_DOMAIN'

    # 别的疾病实体：即使会话里有主题也拒（问的就是另一个病）
    disease = next((t for t in DISEASE_TERMS if t in q), None)
    if disease:
        return False, f'问题涉及「{DISEASE_TERMS[disease]}」，本库未收录该领域的资料', disease, 'OUT_OF_DOMAIN'

    # 器官/指标/症状这类弱词：会话已有主题时属于同一次讨论的追问，放行
    has_topic = bool(memory_topics) and len(q) <= 40
    weak = next((t for t in WEAK_TERMS if t in q), None)
    if weak:
        if has_topic:
            return True, '', '、'.join(list(memory_topics)[:2]), ''
        return False, f'问题涉及「{WEAK_TERMS[weak]}」，本库未收录该领域的资料', weak, 'OUT_OF_DOMAIN'

    # 没有病种词：短追问且会话有主题 → 继承主题放行
    if len(q) <= 20 and memory_topics:
        return True, '', '、'.join(list(memory_topics)[:2]), ''
    return True, '', '', ''


def coverage_summary():
    """覆盖矩阵：给前端/拒答卡用的结构化说明。"""
    return {
        'disease': ['乳腺癌', '肺癌', '鼻咽癌', '乳腺影像（BI-RADS）'],
        'docs': [pretty_doc(p) for p in _known_sources()],
        'can': ['指南原文检索', '分期与分级解释', '治疗方案与适应证', '检查与随访建议'],
        'cannot': ['个体化用药剂量调整', '预后预测', '统计推断', '本库未收录的病种'],
    }


def coverage_text():
    docs = sorted({pretty_doc(p) for p in _known_sources()})
    return '、'.join(f'《{d}》' for d in docs) if docs else '当前库'


_KNOWN_DOCS = []


def _known_sources():
    return _KNOWN_DOCS


def set_known_sources(sources):
    """kb_web / 评测脚本启动时把库里的文档名注册进来，用于生成覆盖范围说明。"""
    global _KNOWN_DOCS
    _KNOWN_DOCS = sorted({str(s) for s in sources})

INTENTS = {
    '症状':    ['乳腺癌的症状有哪些', '鼻咽癌有什么临床表现', '肺癌早期症状'],
    '治疗':    ['乳腺癌怎么治疗', '鼻咽癌的治疗方案', '肺癌的靶向治疗'],
    '药物':    ['曲妥珠单抗是什么药', '内分泌治疗用什么药', '肺癌化疗药物'],
    '检查':    ['乳腺超声怎么做', 'BI-RADS分级是什么意思', '鼻咽癌要做哪些检查'],
    '预防随访': ['乳腺癌术后多久复查', '肺癌的筛查建议', '鼻咽癌的随访'],
    '概念':    ['什么是三阴性乳腺癌', 'HER2阳性是什么意思', '什么是淋巴结转移'],
}

PROMPT = """你是"医学知识库"的问答助手。只能依据【资料】里的内容回答,不得使用资料以外的知识。
写作要求:
1. 第一句给结论,然后用 2-4 个要点展开,总字数 200-350。
2. 每个要点末尾标注来源编号,如 [1];多个来源按升序写 [1][3]。
3. 资料不足以回答时,直接写"资料未提及",并说明缺什么信息。
4. 不写资料里没有的剂量、数值、药名;不确定就写"资料未明确"。
5. 使用规范医学术语,缩写首次出现时给出中文全称,例如"HLA(人类白细胞抗原)"。
6. 不用 Markdown 表格,不用一级标题。

当前问题类型:{intent}

{context}【资料】
{passages}

【问题】{question}

【回答】"""


def doc_name(source):
    """'乳腺癌诊治指南2026_p034' → '乳腺癌诊治指南2026'"""
    return re.sub(r'_p\d{3}$', '', str(source))


def pretty_doc(source):
    """用于展示的书名：去掉页码与扫描件编号，压缩空白。"""
    name = doc_name(source)
    name = re.sub(r'_\d{6,}$', '', name)          # 扫描件尾部编号
    name = re.sub(r'\s+', ' ', name).strip()
    return name


_CITE = re.compile(r'\[(\d+)\]')


def _sort_cite_group(m):
    """[5][1] → [1][5]；重复编号去重。"""
    nums = sorted({int(x) for x in _CITE.findall(m.group(0))})
    return ''.join(f'[{n}]' for n in nums)


def validate_citations(text, n_passages):
    """去掉指向不存在资料的 [n],规整引用编号顺序,并在整段没有任何引用时给出提示。

    大模型偶尔会写 [6] 这种资料里没有的编号,或者一个引用都不标。
    这两种情况都会破坏"可溯源",所以在返回前统一校验一次。
    """
    if not text:
        return text
    bad = {int(x) for x in _CITE.findall(text) if not 1 <= int(x) <= n_passages}
    for b in sorted(bad, reverse=True):
        text = text.replace(f"[{b}]", "")
    text = re.sub(r'(?:\[\d+\]){2,}', _sort_cite_group, text)
    text = re.sub(r"[ \t]+\n", "\n", text).strip()
    stated_missing = ("未提及" in text) or ("资料未明确" in text)
    if text and n_passages and not _CITE.search(text) and not stated_missing:
        text += "\n\n（提示：本条回答未标注引用，以上结论请以来源原文为准。）"
    return text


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
        set_known_sources([m["source"] for m in self.metas])   # 供拒答解释生成"覆盖范围"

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


def refusal_answer(reason, hint_terms='', code='NO_EVIDENCE'):
    """统一的拒答解释卡：为什么拒 / 覆盖什么 / 可以怎么问。"""
    cover = coverage_summary()
    lines = [f'资料未提及：{reason}。']
    if code == 'OUT_OF_DOMAIN':
        lines.append(f'本库收录的是：{"、".join(cover["disease"])}。')
    elif code == 'UNSUPPORTED':
        lines.append('本系统只做指南原文检索与解释，不做个体化用药调整和统计推断。')
    elif code == 'PSEUDO':
        lines.append('本库只依据已收录的指南原文回答，不为没有指南依据的说法背书。')
    lines.append(f'覆盖资料：{coverage_text()}。')
    if hint_terms:
        lines.append(f'已按会话主题「{hint_terms}」尝试检索，仍未找到匹配段落。')
    lines.append('可以把问题限定在上述病种范围内，例如“乳腺癌的内分泌治疗”“肺癌的靶向治疗”。')
    return '\n'.join(lines)


def prepare(model, question, retriever, context="", memory_topics=None):
    """分类 + 闸门 + 检索 + 拒答判定 + 拼 prompt(不调大模型)。answer 与 answer_stream 共用。

    context: 三层记忆拼出的上下文块(长期关注 + 中期摘要 + 最近对话),为空表示首轮。
    memory_topics: 该会话长期关注的主题,用于追问时继承领域。
    """
    intent, intent_score = classify(model, question)

    ok, gate_reason, hit, code = domain_gate(question, memory_topics)
    if not ok:
        return {"refused": True, "answer": refusal_answer(gate_reason, code=code),
                "intent": intent, "intent_score": round(intent_score, 3),
                "sources": [], "gate": hit, "reason_code": code}

    docs, metas, top_sim = retriever.retrieve(question, TOP_K)

    q_bigrams = _bigrams(question)
    overlap = sum(1 for d in docs if q_bigrams & _bigrams(d))
    if top_sim < MIN_SCORE or overlap == 0:
        reason = (f'问题与库内资料的相似度为 {top_sim:.2f}，低于阈值 {MIN_SCORE}'
                  if top_sim < MIN_SCORE else '检索到的段落与问题没有共同词汇')
        code = 'LOW_CONFIDENCE' if top_sim < MIN_SCORE else 'NO_EVIDENCE'
        return {"refused": True, "answer": refusal_answer(reason, code=code),
                "intent": intent, "intent_score": round(intent_score, 3),
                "sources": [], "reason_code": code}
    passages = "\n".join(
        f"[{i+1}]（《{doc_name(m.get('source'))}》第 {m.get('page')} 页）{d}"
        for i, (d, m) in enumerate(zip(docs, metas))
    )
    ctx = (context.strip() + "\n\n") if context and context.strip() else ""
    prompt = PROMPT.format(intent=intent, context=ctx, passages=passages, question=question)
    sources = [{"chunk_id": m["chunk_id"], "source": m["source"], "page": m.get("page"),
                "preview": (d or "")[:140]}
               for d, m in zip(docs, metas)]
    return {"refused": False, "prompt": prompt, "intent": intent,
            "intent_score": round(intent_score, 3), "sources": sources, "docs": docs}


def extractive_answer(model, question, retriever, memory_topics=None):
    """摘录模式:不用大模型,直接返回检索到的原文段落 + 页码出处。零成本、零内存、绝不编造。"""
    p = prepare(model, question, retriever, memory_topics=memory_topics)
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


def answer(model, llm, question, retriever, context="", memory_topics=None):
    p = prepare(model, question, retriever, context=context, memory_topics=memory_topics)
    if p["refused"]:
        return {"answer": p["answer"], "intent": p["intent"],
                "intent_score": p["intent_score"], "refused": True, "sources": []}
    reply = llm.complete([{"role": "user", "content": p["prompt"]}], tools=[])
    text = validate_citations(reply.get("content", ""), len(p["sources"]))
    return {"answer": text, "intent": p["intent"],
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


_cloud_down_until = 0.0


def stream_complete(cfg, messages):
    """云端优先(智谱 glm-4-flash),失败回落本地 Ollama。

    云端连续失败后进入 60 秒冷却:冷却期内直接走本地,避免每次提问都先等一轮超时。
    """
    global _cloud_down_until
    got = False
    if getattr(cfg, "configured", False) and time.time() >= _cloud_down_until:
        try:
            for tok in stream_complete_cloud(cfg, messages):
                got = True
                yield tok
        except Exception:
            _cloud_down_until = time.time() + 60
            if got:
                return
    if got:
        return
    if _ollama_available():
        for tok in stream_complete_ollama(messages):
            yield tok


def stream_complete_cloud(cfg, messages):
    """OpenAI 兼容接口的流式调用,逐段 yield 增量文本。"""
    models = [cfg.model]
    fb = getattr(cfg, "fallback_model", "")
    if fb and fb != cfg.model:
        models.append(fb)
    last_err = None
    for idx, mid in enumerate(models):
        body = {"model": mid, "messages": messages, "stream": True,
                "temperature": getattr(cfg, "temperature", 0.2),
                "max_tokens": getattr(cfg, "max_tokens", 700)}
        if getattr(cfg, "reasoning_effort", ""):
            body["reasoning_effort"] = cfg.reasoning_effort
        try:
            yield from _cloud_stream_once(cfg, body)
            return
        except Exception as e:
            last_err = e
            continue
    if last_err:
        raise last_err


def _cloud_stream_once(cfg, body):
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


def answer_stream(model, cfg, question, retriever, mode="extractive", context="", memory_topics=None):
    """流式回答。mode=extractive:摘录模式(无模型);mode=ai:大模型生成。"""
    if mode == "extractive":
        r = extractive_answer(model, question, retriever, memory_topics=memory_topics)
        yield json.dumps({"type": "meta", "intent": r["intent"], "refused": r["refused"],
                          "sources": r["sources"], "mode": "extractive",
                          "reason_code": r.get("reason_code")}, ensure_ascii=False)
        txt = r["answer"]
        if r["refused"]:
            yield json.dumps({"type": "token", "content": txt}, ensure_ascii=False)
        else:
            for i in range(0, len(txt), 14):
                yield json.dumps({"type": "token", "content": txt[i:i + 14]}, ensure_ascii=False)
        yield json.dumps({"type": "done"}, ensure_ascii=False)
        return
    p = prepare(model, question, retriever, context=context, memory_topics=memory_topics)
    if p["refused"]:
        yield json.dumps({"type": "meta", "intent": p["intent"], "refused": True,
                          "sources": [], "answer": p["answer"], "mode": "ai",
                          "reason_code": p.get("reason_code")}, ensure_ascii=False)
        return
    yield json.dumps({"type": "meta", "intent": p["intent"], "refused": False,
                      "sources": p["sources"], "mode": "ai",
                      "model": getattr(cfg, "model", "")}, ensure_ascii=False)
    parts = []
    for tok in stream_complete(cfg, [{"role": "user", "content": p["prompt"]}]):
        parts.append(tok)
        yield json.dumps({"type": "token", "content": tok}, ensure_ascii=False)
    text = "".join(parts).strip()
    if not text:
        # 云端与本地都不可用:退回摘录,至少让用户拿到可核对的原文
        r = extractive_answer(model, question, retriever, memory_topics=memory_topics)
        fallback = "（AI 服务暂不可用，已切换为原文摘录）\n\n" + r["answer"]
        yield json.dumps({"type": "token", "content": fallback}, ensure_ascii=False)
        yield json.dumps({"type": "final", "text": fallback, "citations_ok": False,
                          "fallback": True}, ensure_ascii=False)
        yield json.dumps({"type": "done"}, ensure_ascii=False)
        return
    cleaned = validate_citations(text, len(p["sources"]))
    yield json.dumps({"type": "final", "text": cleaned,
                      "citations_ok": bool(_CITE.search(cleaned))}, ensure_ascii=False)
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

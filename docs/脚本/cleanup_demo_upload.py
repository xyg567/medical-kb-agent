# -*- coding: utf-8 -*-
"""cleanup_demo_upload.py — 演示上传后清理：把某份 PDF 的块和产物删干净，库回到 4804 块。

用法:
    python cleanup_demo_upload.py "高血压患者健康教育手册（演示用）"
    python cleanup_demo_upload.py "某文件" --dry-run    # 只看会删什么

会删除:
    Chroma 里 chunk_id 以该文件名开头的所有块
    corpus/pdf/<名>.pdf
    corpus/text/<名>_p*.txt
    corpus/pageimg/<名>_p*.png
注意: 清理后需要重启 kb_web.py，服务里的检索器才会丢掉旧数据。
"""
import argparse
import glob
import os
import sys

ROOT = r"D:\medproject"
sys.path.insert(0, os.path.join(ROOT, "code", "kb_agent"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stem", help="上传时的 PDF 文件名（不含 .pdf）")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    stem = args.stem

    import kb_rag
    col = kb_rag.get_collection()
    before = col.count()

    data = col.get(include=["metadatas"])
    ids, metas = data["ids"], data["metadatas"]
    hit_ids = [i for i, m in zip(ids, metas)
               if str(m.get("chunk_id", "")).startswith(stem)]
    hit_pages = sorted({m.get("page") for m in metas if str(m.get("chunk_id", "")).startswith(stem)})

    files = [os.path.join(ROOT, "corpus", "pdf", stem + ".pdf")]
    files += glob.glob(os.path.join(ROOT, "corpus", "text", stem + "_p*.txt"))
    files += glob.glob(os.path.join(ROOT, "corpus", "pageimg", stem + "_p*.png"))
    files = [f for f in files if os.path.exists(f)]

    print(f"文件名      : {stem}")
    print(f"命中块      : {len(hit_ids)} 块" + (f"（页 {min(hit_pages)}–{max(hit_pages)}）" if hit_pages else ""))
    print(f"命中文件    : {len(files)} 个")
    for f in files:
        print("   -", os.path.relpath(f, ROOT))
    print(f"库当前块数  : {before}")

    if args.dry_run:
        print("\n[dry-run] 未做任何修改")
        return

    if not hit_ids and not files:
        print("\n没有该文件的任何痕迹，无需清理。")
        return

    if hit_ids:
        col.delete(ids=hit_ids)
    for f in files:
        os.remove(f)

    after = col.count()
    print(f"\n已删除块    : {len(hit_ids)}")
    print(f"已删除文件  : {len(files)}")
    print(f"库块数      : {before} → {after}")
    print("\n提示: 如果 kb_web.py 正在运行，请重启它（内存里的检索器还留着旧块）。")


if __name__ == "__main__":
    main()

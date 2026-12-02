# -*- coding: utf-8 -*-
"""capture_week3_shots.py — 用 Edge headless + CDP 真实截取知识库网页(第三周周报配图)。

前提: kb_web.py 已在 127.0.0.1:5001 运行。
产出: docs/周报配图/第三周/ 下 4 张 PNG(按内容区裁剪,保证 Word 里文字可读):
    图2_网页摘录问答实测.png     提问 → 摘录原文 + 页码按钮
    图3_页码溯源点击核对原件.png  点页码 → 弹出原 PDF 页图像
    图4_资料外诚实拒答.png       资料外问题 → 拒答 + 覆盖范围
    图5_拒答漏洞_跨病种误答.png   肝癌问题被乳腺癌段落误答
"""
import base64
import json
import os
import subprocess
import time
import urllib.request

from PIL import Image
from websocket import create_connection

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
ROOT = r"D:\medproject"
OUT = os.path.join(ROOT, "docs", "周报配图", "第三周")
PROFILE = os.path.join(ROOT, "env", "tmp", "edge-prof-week3")
PORT = 9333
URL = "http://127.0.0.1:5001/"
BG = (15, 23, 42)  # 页面主题背景 #0f172a


def wait_http(url, timeout=20):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            time.sleep(0.3)
    raise RuntimeError("DevTools 未就绪: " + url)


def crop_band(path, band, pad=26):
    """在给定像素区域内找内容外接框并裁剪(band=None 用整图)。"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = band if band else (0, 0, w, h)
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(w, int(x1)), min(h, int(y1))
    px = im.load()
    left, top, right, bottom = x1, y1, x0, y0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            r, g, b = px[x, y]
            if abs(r - BG[0]) + abs(g - BG[1]) + abs(b - BG[2]) > 36:
                left, right = min(left, x), max(right, x)
                top, bottom = min(top, y), max(bottom, y)
    if right <= left:
        return
    box = (max(0, left - pad), max(0, top - pad), min(w, right + pad), min(h, bottom + pad))
    im.crop(box).save(path)
    print("  cropped ->", im.crop(box).size)


def main():
    os.makedirs(OUT, exist_ok=True)
    proc = subprocess.Popen([
        EDGE, "--headless=new", f"--remote-debugging-port={PORT}",
        f"--user-data-dir={PROFILE}", "--no-first-run", "--no-sandbox",
        "--window-size=1000,1150", "--hide-scrollbars", URL,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        wait_http(f"http://127.0.0.1:{PORT}/json/version")
        pages = []
        for _ in range(30):
            pages = [p for p in wait_http(f"http://127.0.0.1:{PORT}/json/list") if p.get("type") == "page"]
            if pages:
                break
            time.sleep(0.3)
        ws = create_connection(pages[0]["webSocketDebuggerUrl"], timeout=60)
        mid = [0]

        def cmd(method, params=None):
            mid[0] += 1
            ws.send(json.dumps({"id": mid[0], "method": method, "params": params or {}}))
            while True:
                msg = json.loads(ws.recv())
                if msg.get("id") == mid[0]:
                    if "error" in msg:
                        raise RuntimeError(msg["error"])
                    return msg.get("result", {})

        def js(expr):
            r = cmd("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
            return r.get("result", {}).get("value")

        def poll(expr, timeout=40, interval=0.4):
            t0 = time.time()
            while time.time() - t0 < timeout:
                if js(expr):
                    return True
                time.sleep(interval)
            raise TimeoutError("等待超时: " + expr)

        def metrics(wd, ht):
            cmd("Emulation.setDeviceMetricsOverride",
                {"width": wd, "height": ht, "deviceScaleFactor": 2, "mobile": False})

        def shot(name, band_expr=None):
            data = cmd("Page.captureScreenshot", {"format": "png"})["data"]
            path = os.path.join(OUT, name)
            with open(path, "wb") as f:
                f.write(base64.b64decode(data))
            print("saved:", path)
            band = None
            if band_expr:
                rect = js(band_expr)
                if rect:
                    r = json.loads(rect)
                    band = (r[0], r[1], r[2], r[3])
            crop_band(path, band)

        CHAT = ("(function(){var r=document.querySelector('#chat').getBoundingClientRect();"
                "return JSON.stringify([r.left*2,r.top*2,r.right*2,r.bottom*2])})()")
        MODAL = ("(function(){var r=document.getElementById('mi').getBoundingClientRect();"
                 "return JSON.stringify([r.left*2,r.top*2,r.right*2,r.bottom*2])})()")

        cmd("Page.enable")
        cmd("Runtime.enable")
        metrics(1000, 1150)
        cmd("Page.navigate", {"url": URL})
        poll("document.readyState==='complete'")
        poll("document.getElementById('stat') && document.getElementById('stat').textContent.indexOf('块')>=0")

        # ---------- 图2: 摘录问答 ----------
        js("document.getElementById('q').value='乳腺癌的内分泌治疗'; ask();")
        poll("(function(){var b=document.querySelector('.msg.bot');"
             "return !!b && !document.querySelector('.spin') && b.innerText.indexOf('依据知识库')>=0;})()")
        time.sleep(0.6)
        shot("图2_网页摘录问答实测.png", CHAT)

        # ---------- 图3: 点页码看原件 ----------
        js("var c=document.querySelector('.src'); if(c) c.click();")
        time.sleep(0.8)
        poll("document.getElementById('m').classList.contains('open')")
        poll("document.getElementById('mi').complete && document.getElementById('mi').naturalWidth>0")
        time.sleep(0.4)
        shot("图3_页码溯源点击核对原件.png", MODAL)
        js("document.getElementById('m').classList.remove('open')")

        # ---------- 图4: 资料外拒答(窄视口,文字更大) ----------
        metrics(760, 560)
        js("wipe(); document.getElementById('q').value='今天天气怎么样'; ask();")
        poll("(function(){var b=document.querySelector('.msg.bot');"
             "return !!b && !document.querySelector('.spin') && b.innerText.indexOf('资料未提及')>=0;})()", timeout=20)
        time.sleep(0.6)
        shot("图4_资料外诚实拒答.png", CHAT)

        # ---------- 图5: 拒答漏洞(本应拒答,却拿别的病种资料硬答) ----------
        metrics(1000, 1150)
        js("wipe(); document.getElementById('q').value='肝癌的介入治疗适应症'; ask();")
        poll("(function(){var b=document.querySelector('.msg.bot');"
             "return !!b && !document.querySelector('.spin') && b.innerText.indexOf('依据知识库')>=0;})()", timeout=20)
        time.sleep(0.6)
        shot("图5_拒答漏洞_跨病种误答.png", CHAT)

        ws.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        time.sleep(1)


if __name__ == "__main__":
    main()

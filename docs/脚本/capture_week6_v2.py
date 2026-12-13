# -*- coding: utf-8 -*-
"""capture_week6_v2.py — 证据缩略图、侧栏语料分布、浮层翻转。"""
import base64
import json
import os
import subprocess
import time
import urllib.request

from websocket import create_connection

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
OUT = r"D:\medproject\docs\周报配图\第六周"
PROFILE = r"D:\medproject\env\tmp\edge-prof-w6c"
PORT = 9343
URL = "http://127.0.0.1:5001/"
os.makedirs(OUT, exist_ok=True)


def main():
    proc = subprocess.Popen([EDGE, "--headless=new", f"--remote-debugging-port={PORT}",
                             f"--user-data-dir={PROFILE}", "--no-first-run", "--no-sandbox",
                             "--window-size=1440,900", "--hide-scrollbars", URL],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        pages = None
        for _ in range(50):
            try:
                pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=2))
                if any(p.get("type") == "page" for p in pages):
                    break
            except Exception:
                time.sleep(0.3)
        pg = next(p for p in pages if p.get("type") == "page")
        ws = create_connection(pg["webSocketDebuggerUrl"], timeout=120)
        n = [0]

        def cmd(m, params=None):
            n[0] += 1
            ws.send(json.dumps({"id": n[0], "method": m, "params": params or {}}))
            while True:
                r = json.loads(ws.recv())
                if r.get("id") == n[0]:
                    if "error" in r:
                        raise RuntimeError(r["error"])
                    return r.get("result", {})

        def js(expr):
            r = cmd("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
            return r.get("result", {}).get("value")

        def wait_for(expr, timeout=150):
            t0 = time.time()
            while time.time() - t0 < timeout:
                if js(expr):
                    return True
                time.sleep(0.4)
            raise TimeoutError(expr)

        def shot(name):
            data = cmd("Page.captureScreenshot", {"format": "png"})["data"]
            path = os.path.join(OUT, name)
            open(path, "wb").write(base64.b64decode(data))
            print("saved:", path)

        cmd("Page.enable")
        cmd("Runtime.enable")
        cmd("Emulation.setDeviceMetricsOverride",
            {"width": 1440, "height": 900, "deviceScaleFactor": 2, "mobile": False})
        cmd("Page.navigate", {"url": URL})
        wait_for("document.getElementById('stat') && document.getElementById('stat').textContent.indexOf('块')>=0", 40)
        time.sleep(0.6)

        # 清掉本地历史，保证截图干净
        js("localStorage.clear();location.reload();")
        time.sleep(2.5)
        wait_for("document.getElementById('stat') && document.getElementById('stat').textContent.indexOf('块')>=0", 40)

        js("document.getElementById('modeBtn').click();"
           "document.getElementById('q').value='乳腺癌的内分泌治疗'; ask();")
        wait_for("document.querySelectorAll('.thumbs img').length>=1", 120)
        # 等缩略图加载
        time.sleep(2.5)
        js("document.getElementById('chat').scrollTop=260")
        time.sleep(0.5)
        shot("图7_证据缩略图与语料分布.png")

        # 浮层在底部时向上展开：把最后一条引用滚到视口底部
        js("(function(){var s=document.querySelectorAll('sup.c');"
           "var el=s[s.length-1];el.scrollIntoView({block:'end'});})()")
        time.sleep(0.6)
        js("(function(){var s=document.querySelectorAll('sup.c');"
           "var el=s[s.length-1];el.dispatchEvent(new MouseEvent('mouseenter',{bubbles:true}));})()")
        time.sleep(0.6)
        print("tip rect:", js("(function(){var t=document.getElementById('tip');var r=t.getBoundingClientRect();return JSON.stringify({top:Math.round(r.top),bottom:Math.round(r.bottom),h:Math.round(innerHeight)})})()"))
        shot("图8_浮层向上展开.png")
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

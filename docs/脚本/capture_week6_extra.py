# -*- coding: utf-8 -*-
"""capture_week6_extra.py — 会话历史侧栏、拒答卡（理由码）、引用悬停预览。"""
import base64
import json
import os
import subprocess
import time
import urllib.request

from websocket import create_connection

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
OUT = r"D:\medproject\docs\周报配图\第六周"
PROFILE = r"D:\medproject\env\tmp\edge-prof-w6b"
PORT = 9341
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
        time.sleep(0.5)

        # 1) 问一题（建立会话 + 有引用）
        js("document.getElementById('modeBtn').click();"
           "document.getElementById('q').value='乳腺癌的内分泌治疗'; ask();")
        wait_for("document.querySelectorAll('.msg.bot .copy').length>=1", 120)

        # 2) 悬停第一个引用，截浮层
        js("(function(){var s=document.querySelector('sup.c');"
           "if(s){s.dispatchEvent(new MouseEvent('mouseenter',{bubbles:true}));}})()")
        time.sleep(0.6)
        shot("图5_引用悬停预览.png")

        # 3) 问一个域外问题，截拒答卡 + 侧栏
        js("hideTip();document.getElementById('q').value='甲状腺癌怎么治'; ask();")
        wait_for("document.querySelectorAll('.msg.bot.refuse').length>=1", 60)
        time.sleep(0.8)
        shot("图6_拒答卡与历史侧栏.png")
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

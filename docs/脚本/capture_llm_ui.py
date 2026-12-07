# -*- coding: utf-8 -*-
"""capture_llm_ui.py — 截取优化后的前端（首页 + AI 模式回答），用于自检。"""
import base64
import json
import os
import subprocess
import time
import urllib.request

from websocket import create_connection

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
OUT = r"D:\medproject\docs\周报配图\大模型优化"
PROFILE = r"D:\medproject\env\tmp\edge-prof-llm"
URL = "http://127.0.0.1:5001/"
os.makedirs(OUT, exist_ok=True)


def main():
    proc = subprocess.Popen([EDGE, "--headless=new", "--remote-debugging-port=9336",
                             f"--user-data-dir={PROFILE}", "--no-first-run", "--no-sandbox",
                             "--window-size=1400,900", "--hide-scrollbars", URL],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                pages = json.load(urllib.request.urlopen("http://127.0.0.1:9336/json/list", timeout=2))
                page = next(p for p in pages if p.get("type") == "page")
                break
            except Exception:
                time.sleep(0.3)
        ws = create_connection(page["webSocketDebuggerUrl"], timeout=60)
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

        def poll(expr, timeout=90):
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
            {"width": 1400, "height": 900, "deviceScaleFactor": 2, "mobile": False})
        cmd("Page.navigate", {"url": URL})
        poll("document.getElementById('stat') && document.getElementById('stat').textContent.indexOf('块')>=0", 30)
        time.sleep(0.5)
        shot("home.png")

        js("document.getElementById('modeBtn').click(); document.getElementById('q').value='乳腺癌的内分泌治疗'; ask();")
        poll("document.querySelector('.copy') !== null", 120)
        time.sleep(0.5)
        shot("ai_answer.png")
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

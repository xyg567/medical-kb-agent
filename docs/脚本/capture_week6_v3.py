# -*- coding: utf-8 -*-
"""capture_week6_v3.py — 回答卡片化（桌面）与移动端抽屉。"""
import base64
import json
import os
import subprocess
import time
import urllib.request

from websocket import create_connection

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
OUT = r"D:\medproject\docs\周报配图\第六周"
PROFILE = r"D:\medproject\env\tmp\edge-prof-w6d"
PORT = 9345
URL = "http://127.0.0.1:5001/"


def main():
    os.makedirs(OUT, exist_ok=True)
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

        def js(e):
            r = cmd("Runtime.evaluate", {"expression": e, "returnByValue": True, "awaitPromise": True})
            return r.get("result", {}).get("value")

        def wait_for(e, timeout=150):
            t0 = time.time()
            while time.time() - t0 < timeout:
                if js(e):
                    return True
                time.sleep(0.4)
            raise TimeoutError(e)

        def shot(name):
            data = cmd("Page.captureScreenshot", {"format": "png"})["data"]
            p = os.path.join(OUT, name)
            open(p, "wb").write(base64.b64decode(data))
            print("saved:", p)

        cmd("Page.enable")
        cmd("Runtime.enable")
        cmd("Emulation.setDeviceMetricsOverride",
            {"width": 1440, "height": 900, "deviceScaleFactor": 2, "mobile": False})
        cmd("Page.navigate", {"url": URL})
        wait_for("document.getElementById('stat') && document.getElementById('stat').textContent.indexOf('块')>=0", 90)
        js("localStorage.clear();location.reload();")
        time.sleep(4)
        wait_for("document.getElementById('stat') && document.getElementById('stat').textContent.indexOf('块')>=0", 90)

        js("document.getElementById('modeBtn').click();"
           "document.getElementById('q').value='乳腺癌的内分泌治疗'; ask();")
        wait_for("document.querySelectorAll('.msg.bot .copy').length>=1", 120)
        time.sleep(2.0)
        shot("图9_回答卡片化.png")

        # 移动端
        cmd("Emulation.setDeviceMetricsOverride",
            {"width": 420, "height": 860, "deviceScaleFactor": 2, "mobile": True})
        time.sleep(1.0)
        js("openSide()")
        time.sleep(0.8)
        shot("图10_移动端抽屉.png")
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

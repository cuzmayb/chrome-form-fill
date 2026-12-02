#!/usr/bin/env python3
"""cjs.sh와 같은 일을 Chrome DevTools Protocol로 한다(Windows, macOS, Linux).

  python cdp.py "<js 표현식>" <URL 조각> [--port 9222]
  python cdp.py @fill.js <URL 조각>          # JS를 파일에서 읽는다(셸 치환이 필요 없다)

Chrome은 --remote-debugging-port와 기본이 아닌 --user-data-dir로 띄워야 한다
(Chrome 136+는 기본 프로필에서 포트를 무시한다). README 참고.
cjs.sh처럼 noleave.js를 먼저 돌리고 confirm/alert를 덮어쓴다. CDP는 페이지 월드에서 실행하므로
페이지가 직접 부르는 alert까지 막힌다.
필요: pip install websocket-client

출력: JS 반환값. 탭이 없으면 NO_TAB, 포트가 안 열려 있으면 NO_CHROME, JS 예외는 JSERR: ...
"""
import argparse
import json
import pathlib
import sys
import urllib.request

try:
    import websocket
except ImportError:
    sys.exit("websocket-client가 없다. pip install websocket-client")

HERE = pathlib.Path(__file__).resolve().parent


def attach(match, port):
    """URL에 match가 든 첫 탭의 웹소켓을 돌려준다. 못 붙으면 사유 문자열."""
    try:
        tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5))
    except OSError:
        return f"NO_CHROME: 127.0.0.1:{port}에 디버깅 포트가 없다. --remote-debugging-port={port}로 Chrome을 띄운다"
    tab = next((t for t in tabs if t["type"] == "page" and match in t["url"]), None)
    if not tab:
        return "NO_TAB"
    return websocket.create_connection(tab["webSocketDebuggerUrl"], suppress_origin=True, timeout=60)


def call(ws, method, **params):
    ws.send(json.dumps({"id": 1, "method": method, "params": params}))
    while True:
        m = json.loads(ws.recv())
        if m.get("id") == 1:
            return m


def evaluate(ws, js):
    """JS를 돌려 반환값을 문자열로. 예외는 JSERR: ..."""
    m = call(ws, "Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True)
    if "error" in m:
        return "CDPERR: " + json.dumps(m["error"])
    r = m["result"]
    if "exceptionDetails" in r:
        return "JSERR: " + r["exceptionDetails"].get("exception", {}).get("description", "")[:400]
    v = r["result"].get("value")
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def run(js, match, port):
    ws = attach(match, port)
    if isinstance(ws, str):
        return ws
    pre = (HERE / "noleave.js").read_text(encoding="utf-8")
    try:
        return evaluate(ws, pre + ";window.confirm=()=>true;window.alert=()=>{};" + js)
    finally:
        ws.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("js", help="JS 표현식 또는 @파일")
    ap.add_argument("match", help="탭 URL에 들어 있는 조각")
    ap.add_argument("--port", type=int, default=9222)
    a = ap.parse_args()
    js = pathlib.Path(a.js[1:]).read_text(encoding="utf-8") if a.js.startswith("@") else a.js
    print(run(js, a.match, a.port))

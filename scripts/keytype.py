#!/usr/bin/env python3
"""값 주입(formjs.py fill)이 저장에 안 붙는 칸에 실제 키 이벤트로 친다. cdp.py와 같은 Chrome에 CDP로 붙는다.

  python keytype.py '<CSS 셀렉터>' '<값>' <URL 조각> [--port 9222]
  python keytype.py '<CSS 셀렉터>' @text.txt <URL 조각>     # 값을 파일에서 읽는다

칸의 기존 값을 지우고 글자마다 keyDown/keyUp을 보낸다. 페이지는 사람이 친 것과 같은 trusted 이벤트를 받는다.
줄바꿈은 textarea에서만 Enter로 친다. input에서 Enter는 폼을 제출할 수 있어 거부한다(NEWLINE).

출력: TYPED 칸길이/원본길이 셀렉터. 칸이 없으면 MISSING, 여럿이면 MULTI n.
"""
import argparse
import json
import pathlib

import cdp

FOCUS = """(()=>{const m=document.querySelectorAll(%s),e=m[0];
if(!e)return "MISSING";if(m.length>1)return "MULTI "+m.length;
if(%s&&e.tagName!=="TEXTAREA")return "NEWLINE";
e.scrollIntoView({block:"center"});e.focus();if(e.select)e.select();return "ok "+e.value.length})()"""


def key(ws, **p):
    cdp.call(ws, "Input.dispatchKeyEvent", type="keyDown", **p)
    p.pop("text", None)
    cdp.call(ws, "Input.dispatchKeyEvent", type="keyUp", **p)


def type_into(sel, text, match, port):
    ws = cdp.attach(match, port)
    if isinstance(ws, str):
        return ws
    text = text.replace("\r\n", "\n")
    try:
        cdp.call(ws, "Emulation.setFocusEmulationEnabled", enabled=True)
        r = cdp.evaluate(ws, FOCUS % (json.dumps(sel), "true" if "\n" in text else "false"))
        if not r.startswith("ok "):
            return f"{r} {sel}"
        if r != "ok 0":
            key(ws, key="Backspace", code="Backspace", windowsVirtualKeyCode=8)
        for ch in text:
            if ch == "\n":
                key(ws, key="Enter", code="Enter", windowsVirtualKeyCode=13, text="\r")
            else:
                key(ws, key=ch, text=ch)
        n = cdp.evaluate(ws, "document.querySelector(%s).value.replace(/\\r\\n/g,'\\n').length" % json.dumps(sel))
    finally:
        ws.close()
    return f"TYPED {n}/{len(text)} {sel}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("selector")
    ap.add_argument("text", help="칠 값 또는 @파일")
    ap.add_argument("match", help="탭 URL에 들어 있는 조각")
    ap.add_argument("--port", type=int, default=9222)
    a = ap.parse_args()
    text = pathlib.Path(a.text[1:]).read_text(encoding="utf-8") if a.text.startswith("@") else a.text
    print(type_into(a.selector, text, a.match, a.port))

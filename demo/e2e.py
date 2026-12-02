#!/usr/bin/env python3
"""demo/form.html을 헤드리스 Chrome에 띄워 scan → fill → 임시저장 → 새로고침 → check를 끝까지 돌린다.

  python demo/e2e.py

Chrome과 websocket-client가 필요하다. Chrome을 못 찾으면 CHROME=<실행 파일 경로>로 알려 준다.
임시 프로필과 빈 포트를 쓰므로 평소 쓰는 Chrome은 건드리지 않는다.
"""
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import cdp  # noqa: E402
import formjs  # noqa: E402
import keytype  # noqa: E402

CANDIDATES = (
    os.environ.get("CHROME"),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    shutil.which("google-chrome"),
    shutil.which("chromium"),
    shutil.which("chromium-browser"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
)


def main():
    chrome = next((p for p in CANDIDATES if p and os.path.exists(p)), None)
    if not chrome:
        sys.exit("Chrome을 못 찾았다. CHROME=<실행 파일 경로>로 알려 준다")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    profile = tempfile.mkdtemp(prefix="chrome-form-fill-e2e-")
    proc = subprocess.Popen(
        [chrome, "--headless", f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
         "--no-first-run", (ROOT / "demo" / "form.html").as_uri()],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        check(port)
    finally:
        proc.terminate()
        proc.wait()
        shutil.rmtree(profile, ignore_errors=True)
    print("e2e ok")


def check(port):
    def run(js):
        return cdp.run(js, "demo/form.html", port)

    def script(name):
        return (ROOT / "scripts" / name).read_text(encoding="utf-8")

    def loaded():
        for _ in range(50):
            if run("document.readyState==='complete'&&!window.stale") == "true":
                return
            time.sleep(0.2)
        sys.exit("페이지가 뜨지 않았다")

    def status(out):
        return [line.split()[0] for line in out.splitlines()]

    loaded()
    values = json.loads((ROOT / "demo" / "values.example.json").read_text(encoding="utf-8"))

    # scan: 보이는 칸 8개와 버튼 2개, 셀렉터마다 요소 하나
    scan = run(script("scan.js"))
    rows = [line.split("\t") for line in scan.splitlines()]
    sels = [r[0] for r in rows]
    assert [r[1] for r in rows].count("button") == 2 and len(rows) == 10, scan
    assert ["#save", "button", "-", '""', "임시저장"] in rows, scan
    assert "BA=학사|MA=석사" in scan, scan
    for want in ("#name", 'input[name="phone"]', 'select[name="degree"]', 'textarea[name="award"]', "#q1"):
        assert want in sels, scan
    hits = json.loads(run("JSON.stringify(%s.map(s=>document.querySelectorAll(s).length))" % json.dumps(sels)))
    assert hits == [1] * 10, (hits, scan)
    assert "휴대폰" in scan and "지원동기" in scan, scan

    # fill: name이 겹치는 칸은 MULTI로 건너뛴다
    out = run(formjs.build("fill", values))
    assert status(out) == ["OK", "OK", "OK", "MULTI", "OK", "OK"], out
    assert run("document.documentElement.dataset.noleave") == "1"
    assert run("document.getElementById('cnt').textContent") == "%d/800" % len(values["#q1"])

    # 임시저장: 확인창 두 번
    run("document.getElementById('save').click()")
    assert run(script("ok.js")).startswith("ok: 저장하시겠습니까"), "첫 확인창"
    assert run(script("ok.js")).startswith("ok: 저장했습니다"), "둘째 확인창"
    assert run(script("ok.js")) == "no dialog"

    # 새로고침 뒤 check: 키 입력만 받는 칸은 화면에 보였어도 DIFF
    run("window.stale=1;location.reload()")
    loaded()
    out = run(formjs.build("check", values))
    assert status(out) == ["MATCH", "MATCH", "MATCH", "MULTI", "DIFF", "MATCH"], out

    # keytype: 실제 키 이벤트로 치면 그 칸도 저장된다. 줄바꿈은 textarea에서만 친다
    award = 'textarea[name="award"]'
    assert keytype.type_into(award, values[award], "demo/form.html", port) == "TYPED 11/11 " + award
    assert keytype.type_into("#q1", values["#q1"], "demo/form.html", port) == "TYPED 28/28 #q1"
    assert keytype.type_into("#name", "a\nb", "demo/form.html", port) == "NEWLINE #name"
    run("document.getElementById('save').click()")
    run(script("ok.js"))
    run(script("ok.js"))
    run("window.stale=1;location.reload()")
    loaded()
    out = run(formjs.build("check", values))
    assert status(out) == ["MATCH", "MATCH", "MATCH", "MULTI", "MATCH", "MATCH"], out

    # 못 쓰는 칸과 오류 보고
    out = run(formjs.build("fill", {'input[name="agree"]': "on", "h1": "x", "#없음": "x", "[[": "x"}))
    assert status(out) == ["SKIP", "SKIP", "MISSING", "ERR"], out
    assert run("nope()").startswith("JSERR: ")
    assert cdp.run("1", "no-such-tab", port) == "NO_TAB"
    assert cdp.run("1", "x", 1).startswith("NO_CHROME")


if __name__ == "__main__":
    main()

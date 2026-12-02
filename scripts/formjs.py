#!/usr/bin/env python3
"""값 dict(JSON)에서 cjs.sh / cdp.py에 넘길 JS를 만든다.

  formjs.py fill  values.json  > fill.js    # native setter + input/change/blur, 칸별 넣은 길이를 돌려준다
  formjs.py check values.json  > check.js   # 저장·새로고침 뒤 칸별 MATCH/DIFF를 돌려준다

values.json: {"CSS 셀렉터": "값", ...}. 값은 전부 문자열이고, 셀렉터는 칸 하나를 가리켜야 한다.
한글 본문을 셸 따옴표로 직접 넣으면 깨지므로 json.dumps로 리터럴을 박는다.

칸마다 한 줄이 나온다.
  OK / LEN   fill: 넣은 직후 길이가 같다 / 다르다(maxlength, 자동 서식, select에 없는 값)
  MATCH/DIFF check: 지금 칸의 값이 원본과 같다 / 다르다
  MISSING    셀렉터에 걸리는 요소가 없다
  MULTI n    셀렉터에 n개가 걸린다. 엉뚱한 칸에 쓰지 않으려고 건너뛴다
  SKIP type  checkbox·radio·file, 또는 input/textarea/select가 아닌 요소. 클릭으로 따로 처리한다
  ERR        셀렉터 문법 오류 등. 그 칸만 건너뛰고 나머지는 계속한다
"""
import json
import sys

# 칸 하나를 찾아 e에 둔다. 못 쓰는 칸이면 사유를 out에 적고 건너뛴다.
PICK = """const m=document.querySelectorAll(s),e=m[0];
 if(!e){out.push("MISSING "+s);continue}
 if(m.length>1){out.push("MULTI "+m.length+" "+s);continue}
 const P={TEXTAREA:HTMLTextAreaElement,SELECT:HTMLSelectElement,INPUT:HTMLInputElement}[e.tagName];
 if(!P||/^(checkbox|radio|file)$/.test(e.type)){out.push("SKIP "+(P?e.type:e.tagName.toLowerCase())+" "+s);continue}
 const want=v.replace(/\\r\\n/g,"\\n");"""

SET = """(()=>{const d=%s,out=[];
for(const[s,v]of Object.entries(d)){try{""" + PICK + """
 e.focus();Object.getOwnPropertyDescriptor(P.prototype,"value").set.call(e,v);
 for(const t of["input","change"])e.dispatchEvent(new Event(t,{bubbles:true}));
 e.blur();out.push((e.value.length===want.length?"OK ":"LEN ")+e.value.length+"/"+want.length+" "+s)
}catch(x){out.push("ERR "+s+" "+x.message)}}
return out.join("\\n")})()"""

CHECK = """(()=>{const d=%s,out=[];
for(const[s,v]of Object.entries(d)){try{""" + PICK + """
 const got=e.value.replace(/\\r\\n/g,"\\n");
 out.push((got===want?"MATCH ":"DIFF  ")+got.length+"/"+want.length+" "+s)
}catch(x){out.push("ERR "+s+" "+x.message)}}
return out.join("\\n")})()"""


def build(mode, values):
    if not isinstance(values, dict):
        raise ValueError('values.json은 {"CSS 셀렉터": "값"} 객체여야 한다')
    bad = [k for k, v in values.items() if not isinstance(v, str)]
    if bad:
        raise ValueError("값은 문자열이어야 한다(숫자도 따옴표로): " + ", ".join(bad))
    return {"fill": SET, "check": CHECK}[mode] % json.dumps(values, ensure_ascii=False)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        js = build("check", {"#a": 'x"\n줄'})
        assert '"#a": "x\\"\\n줄"' in js and "MATCH" in js, js
        assert '"100%s"' in build("fill", {"#a": "100%s"})
        for bad in ({"#a": 1}, ["#a"]):
            try:
                build("fill", bad)
            except ValueError:
                continue
            raise AssertionError(bad)
        print("self-check ok")
    elif len(sys.argv) != 3 or sys.argv[1] not in ("fill", "check"):
        sys.exit("usage: formjs.py fill|check values.json   (인자 없이 돌리면 자체 검사)")
    else:
        with open(sys.argv[2], encoding="utf-8") as f:
            values = json.load(f)
        try:
            print(build(sys.argv[1], values))
        except ValueError as e:
            sys.exit(f"{sys.argv[2]}: {e}")

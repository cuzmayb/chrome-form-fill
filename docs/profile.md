# 어떤 이력서든 `values.json`으로

입력 스크립트는 `values.json`(한 사이트의 CSS 셀렉터 → 값)을 받는다. 이력서는 PDF, Markdown, Word 등 형식이 제각각이다. 가운데에 파일 하나를 두면 어떤 형식이든 같은 꼴로 모인다.

```
resume.pdf / resume.md / resume.docx  →  profile.json  →  values.json (사이트별)  →  formjs.py fill
```

## 1. 이력서 → `profile.json` (사람마다 한 번)

`profile.example.json`을 `profile.json`으로 복사하고 이력서 내용으로 채운다. 예시 값은 지어낸 것이고, 키는 그대로 둔다.

- **프로필의 날짜는 `YYYY-MM`.** 사이트는 `YYYY.MM.DD`, `MM/YYYY`, 연·월 분리 칸 등 제각각이다. 변환은 여기가 아니라 2단계에서 한다.
- **사실 하나는 한 곳에.** 이력서 한쪽에는 「Fluent」, 다른 쪽에는 시험 점수가 있으면 실제로 넣을 쪽을 골라 프로필에 적는다.
- `profile.json`에는 개인 정보가 들어간다. git에 올리지 않는다(`.gitignore`에 이미 있다).

### 텍스트 뽑기

코딩 에이전트가 있으면 이력서 파일과 `profile.example.json`을 주고, 지어내지 말고 채우라고 한다. 에이전트는 PDF, Markdown, Word를 바로 읽는다. 없으면 텍스트를 뽑아 직접 채운다.

| 형식 | 명령 |
|---|---|
| Markdown, 일반 텍스트 | 그대로 읽는다 |
| Word `.docx` | `pip install python-docx` 후 `python -c "import docx,sys;print('\n'.join(p.text for p in docx.Document(sys.argv[1]).paragraphs))" resume.docx` |
| PDF | `pip install pypdf` 후 `python -c "import pypdf,sys;print('\n'.join(p.extract_text() for p in pypdf.PdfReader(sys.argv[1]).pages))" resume.pdf` |
| 스캔 PDF(이미지뿐) | 위 명령은 빈 결과를 낸다. OCR을 먼저 돌리거나 프로필을 손으로 친다 |

`.docx` 명령은 본문 문단만 읽는다. 표나 텍스트 상자로 만든 이력서는 그 부분이 빠지니 원본과 대조한다.

## 2. `profile.json` → `values.json` (사이트마다 한 번)

`method.md` 1절의 칸 스캔으로 그 사이트의 실제 셀렉터를 찾고 프로필 키와 짝짓는다. 값 주입 대신 실제 키 입력이나 클릭이 필요한 칸(Workday 날짜·드롭다운 등)은 `docs/sites.md`에 있다. 그런 칸은 `values.json`에서 빼고 따로 처리한다.

```python
import json
p = json.load(open("profile.json", encoding="utf-8"))
yyyy, mm = p["education"][0]["end"].split("-")
values = {
    "input[name='userName']": p["name"]["last"] + p["name"]["first"],  # 스캔한 셀렉터로 바꾼다
    "input[name='email']":    p["email"],
    "input[name='gradDate']": f"{yyyy}.{mm}.28",                       # 이 사이트는 YYYY.MM.DD
}
json.dump(values, open("values.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
```

짝짓는 스크립트는 사이트마다 남겨 둔다. 같은 채용 시스템에 다음에 지원할 때 다시 쓴다.

## 3. 사이트가 이력서를 읽게 한 뒤 대조

이력서를 올리면 폼을 자동으로 채워 주는 ATS가 있다. 자동 파싱은 작게 틀리는 경우가 많다(경력이 합쳐지거나, 날짜가 바뀌거나, 학점 만점이 빠진다). 이력서를 올려 채우게 한 다음, 그래도 프로필로 `values.json`을 만들어 `formjs.py check`만 돌린다. `DIFF`가 난 칸이 파서가 틀린 칸이고, 그 칸만 `fill`로 고친다.

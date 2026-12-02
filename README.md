# chrome-form-fill

한국 기업 채용 사이트 지원서를 로그인해 둔 Google Chrome에서 스크립트로 채우고, 저장된 값을 다시 읽어 원본과 대조하는 방법과 도구. macOS, Windows, Linux에서 쓴다.

> Fill job-application forms in the Chrome you are already logged in to, then read every field back after saving and diff it against what you meant to enter. The docs are in Korean because the site notes cover Korean hiring portals. The scripts work on any web form.

에이전트(Claude Code 등)가 지원서를 대신 채울 때 쓰려고 만들었다. 「입력 후 화면 값을 확인하라」는 원칙만으로는 부족했다. 화면에는 새 값이 보이는데 서버에는 옛 값이 남거나, 날짜 피커가 입력을 받고 버리거나, 드롭다운 값이 엉뚱한 칸에 들어갔다. 사이트마다 저장이 조용히 실패하는 방식이 달랐고, 그걸 사이트별로 기록한 게 `docs/sites.md`다.

## 방식

1. 사용자가 직접 로그인한다. 스크립트는 비밀번호를 치지 않는다.
2. 헬퍼가 그 탭에서 JS를 돌린다. 스크린샷 없이 텍스트만 오간다.
   - macOS: `scripts/cjs.sh`가 평소 쓰는 Chrome에 AppleScript로 붙는다.
   - Windows / Linux(macOS에서도 된다): `scripts/cdp.py`가 디버깅 포트와 별도 프로필로 띄운 Chrome에 DevTools Protocol로 붙는다.
3. `scripts/scan.js`로 칸을 훑어 셀렉터를 뽑고, `{"셀렉터": "값"}` 꼴의 `values.json`을 만든다.
4. 값은 프로토타입의 native setter로 넣고 `input`/`change`/`blur`를 쏜다. React·Vue 상태가 따라온다.
5. 임시저장 → 새로고침 → 칸마다 다시 읽어 `MATCH`/`DIFF`를 코드로 비교한다(`scripts/formjs.py check`).
6. 비밀번호, 본인인증, 서약 체크, 최종 제출은 사람이 한다.

## 준비

- Google Chrome, Python 3

**macOS (`cjs.sh`):** Chrome 메뉴 바 **보기 → 개발자 → Apple Events의 자바스크립트 허용** 켜기(`chrome://settings`에는 없다). 켜 두는 동안 이 맥의 다른 프로그램도 AppleScript로 Chrome 탭에서 JS를 돌릴 수 있으니, 지원서 작업이 끝나면 끈다.

**Windows / Linux (`cdp.py`):** `pip install websocket-client` 후 디버깅 포트와 전용 프로필 폴더로 Chrome을 띄운다. Chrome 136+는 기본 프로필에서 포트를 무시하므로([Chrome 블로그](https://developer.chrome.com/blog/remote-debugging-port)) 이 프로필에서 지원 사이트마다 한 번 로그인한다. 로그인은 폴더에 남는다.

```bat
:: Windows
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir=%USERPROFILE%\chrome-apply
```

```bash
# Linux
google-chrome --remote-debugging-port=9222 --user-data-dir="$HOME/chrome-apply"
```

이 Chrome이 떠 있는 동안 포트는 내 컴퓨터의 어느 프로그램이든 접근할 수 있다. 끝나면 닫는다.

**설치 없이:** `scan.js`나 `formjs.py`가 만든 JS를 지원서 탭의 개발자 도구 콘솔(F12)에 붙여 넣는다. OS와 상관없이 되지만 자동화는 안 된다.

## 에이전트 스킬로 쓰기

저장소 루트의 `SKILL.md`가 에이전트용 절차다. 스킬 폴더에 저장소를 통째로 받는다.

```bash
git clone https://github.com/cuzmayb/chrome-form-fill ~/.claude/skills/chrome-form-fill
```

[skills CLI](https://github.com/vercel-labs/skills)를 쓰면 `npx skills add cuzmayb/chrome-form-fill`. 그다음 에이전트에게 「이 지원서 채워줘」라고 하면 된다. 로그인과 최종 제출은 그래도 사람이 한다.

## 먼저 연습용 폼으로 해 보기

`demo/form.html`은 서버 없이 localStorage에 저장하는 가짜 지원서다. name이 겹치는 칸과, 화면에는 값이 보이는데 저장은 안 되는 칸이 하나씩 들어 있다. 실제 사이트에 쓰기 전에 준비가 됐는지 여기서 확인한다.

```bash
open -a "Google Chrome" demo/form.html                      # macOS. 다른 OS는 디버깅 포트로 띄운 Chrome에서 연다
scripts/cjs.sh @scripts/scan.js demo/form.html              # 칸 목록
python3 scripts/formjs.py fill demo/values.example.json > fill.js
scripts/cjs.sh @fill.js demo/form.html                      # 넣기
```

「임시저장」을 누르고 확인창을 닫은 뒤 새로고침하고 대조한다.

```bash
python3 scripts/formjs.py check demo/values.example.json > check.js
scripts/cjs.sh @check.js demo/form.html
# MATCH 3/3 #name
# MULTI 2 input[name="school"]          ← 두 칸이 걸려서 건너뛰었다. scan.js가 준 셀렉터로 바꾼다
# DIFF  0/11 textarea[name="award"]     ← 「저장했습니다」가 떴지만 저장되지 않았다
```

`DIFF`가 난 칸은 손으로 치거나, 디버깅 포트로 띄운 Chrome이면 `python3 scripts/keytype.py 'textarea[name="award"]' '교내 경진대회 장려상' demo/form.html`로 친 뒤 다시 저장하고 대조한다.

Windows와 Linux에서는 `scripts/cjs.sh` 자리에 `python scripts/cdp.py`를 쓴다.

## 사용 예 (macOS)

```bash
# 1. 칸 훑기 (URL에 'recruiter.co.kr'이 든 탭). 셀렉터, 종류, 길이/한도, 현재 값, 라벨이 한 줄씩 나온다
scripts/cjs.sh @scripts/scan.js recruiter.co.kr
# textarea[name="q1"]	textarea	0/800	""	지원동기
# select[name="degree"]	select	0/-	""	최종학력	=고르기|BA=학사|MA=석사     ← select에는 값(BA)을 넣는다
# #save	button	-	""	임시저장                                          ← 버튼도 나온다

# 2. 넣을 값: {"CSS 셀렉터": "값"}. 값은 전부 문자열
cat > values.json <<'EOF'
{"textarea[name=\"q1\"]": "지원 동기 본문...", "input[name=\"phone\"]": "010-0000-0000"}
EOF

# 3. 넣기
python3 scripts/formjs.py fill values.json > fill.js
scripts/cjs.sh @fill.js recruiter.co.kr
# OK 812/812 textarea[name="q1"] ...

# 4. 사이트의 임시저장을 누르고 확인창 닫기
scripts/cjs.sh @scripts/ok.js recruiter.co.kr

# 5. 새로고침 뒤 대조
python3 scripts/formjs.py check values.json > check.js
scripts/cjs.sh @check.js recruiter.co.kr
# MATCH 812/812 textarea[name="q1"] ...
```

## 사용 예 (Windows)

```bat
python scripts\cdp.py @scripts\scan.js recruiter.co.kr

python scripts\formjs.py fill values.json > fill.js
python scripts\cdp.py @fill.js recruiter.co.kr
:: OK 812/812 textarea[name="q1"] ...

:: 사이트에서 임시저장, 새로고침 뒤
python scripts\formjs.py check values.json > check.js
python scripts\cdp.py @check.js recruiter.co.kr
:: MATCH 812/812 textarea[name="q1"] ...
```

## 출력 읽기

`fill`과 `check`는 칸마다 한 줄을 찍는다. 뒤의 숫자는 `칸의 길이/원본 길이`다.

| 줄 머리 | 뜻 | 할 일 |
|---|---|---|
| `OK` | 넣은 직후 길이가 원본과 같다 | 저장하고 `check`로 넘어간다 |
| `LEN` | 넣은 직후 길이가 다르다 | maxlength, 자동 서식(전화번호 하이픈), select에 없는 값을 의심한다 |
| `MATCH` | 지금 칸의 값이 원본과 같다 | 없음 |
| `DIFF` | 지금 칸의 값이 원본과 다르다 | 저장이 안 붙었다. `docs/sites.md`에서 그 사이트를 찾고, 없으면 `scripts/keytype.py`로 실제 키 이벤트를 보낸다 |
| `MISSING` | 셀렉터에 걸리는 칸이 없다 | 탭·단계가 맞는지 보고 `scan.js`를 다시 돌린다 |
| `MULTI n` | 셀렉터에 n칸이 걸려 건너뛰었다 | `scan.js`가 준 셀렉터로 바꾼다 |
| `SKIP` | checkbox·radio·file이거나 입력 칸이 아니다 | 클릭으로 따로 처리한다 |
| `ERR` | 셀렉터 문법 오류 등 | 그 줄의 메시지를 본다. 나머지 칸은 처리됐다 |

헬퍼에는 URL 조각을 꼭 준다. 조각이 든 탭이 없으면 `NO_TAB`, JS가 예외를 내면 `JSERR: ...`를 찍는다. `cdp.py`는 디버깅 포트가 안 열려 있으면 `NO_CHROME`도 낸다.

## 파일

| 파일 | 내용 |
|---|---|
| `SKILL.md` | 에이전트용 절차. 사람은 이 README와 `docs/method.md`를 읽는다 |
| `scripts/cjs.sh` | macOS. URL 조각이 든 Chrome 탭에서 JS 실행. `@file.js`는 파일에서 JS를 읽는다. 매번 `noleave.js`를 먼저 돌리고 confirm/alert를 덮어쓴다 |
| `scripts/cdp.py` | 모든 OS. `cjs.sh`와 같은 일을 CDP로 한다. `--port`(기본 9222) |
| `scripts/scan.js` | 보이는 입력 칸마다 그 칸만 가리키는 셀렉터, 종류, 길이/한도, 현재 값, 라벨을 돌려준다. select는 고를 수 있는 값, 버튼은 글자도 준다 |
| `scripts/keytype.py` | CDP 전용. 값 주입이 저장에 안 붙는 칸에 글자마다 실제 키 이벤트를 보낸다 |
| `scripts/formjs.py` | 값 JSON에서 넣기/대조 JS를 만든다. 인자 없이 돌리면 자체 검사 |
| `scripts/ok.js` | 화면에 뜬 레이어 확인창의 「확인」(또는 OK)을 누르고 그 창의 문구를 돌려준다 |
| `scripts/noleave.js` | 「사이트에서 나가시겠습니까?」(beforeunload) 창을 페이지 월드에서 끈다 |
| `demo/form.html`, `demo/values.example.json` | 연습용 폼과 예시 값 |
| `demo/e2e.py` | 헤드리스 Chrome에서 scan → fill → 임시저장 → 새로고침 → check를 끝까지 돌리는 검사. `python3 demo/e2e.py` |
| `profile.example.json` | 이력서 형식과 상관없이 쓰는 개인 정보 틀. `profile.json`으로 복사해 쓴다(git 제외) |
| `docs/profile.md` | PDF / Markdown / Word 이력서 → `profile.json` → 사이트별 `values.json`, ATS 이력서 자동 파싱 대조 |
| `docs/method.md` | 입력·검증 절차, CDP 경로, 공통 함정 |
| `docs/sites.md` | 사이트별 함정: recruiter.co.kr(MRS2), 한화(hanwhain, 한화오션), CJ, GS칼텍스, 두산, 풍산, pearbranch, Workday, SuccessFactors |

## 이 저장소를 쓰는 경우

- **내 브라우저, 내 로그인 그대로.** macOS에서는 평소 쓰는 Chrome에 AppleScript로 붙는다. 확장 설치도, 별도 프로필도, 두 번째 로그인도 없다. 이렇게 붙는 다른 지원서 도구는 찾지 못했다.
- **다시 읽기 전에는 저장된 걸로 치지 않는다.** `formjs.py check`가 저장·새로고침 뒤 칸마다 원본과 비교해 보고서에 붙일 수 있는 `MATCH`/`DIFF`를 찍는다.
- **채우는 법보다 실패하는 방식을 적었다.** 저장된 것처럼 보이고 안 된 칸, 실제 키 입력이 필요한 칸, 다른 칸에 값을 쓰는 드롭다운.
- **한국 채용 사이트.** recruiter.co.kr(MRS2), 한화, CJ, GS칼텍스, 두산, 풍산, pearbranch를 다룬다. 아래 프로젝트들은 다루지 않는다.
- **작다.** 셸 스크립트 하나, JS 조각 셋, 짧은 Python 스크립트 둘. 에이전트가 쓰기 전에 전부 읽을 수 있고, 사람도 몇 분이면 검토한다.
- **제출 전에 멈춘다.** 비밀번호, 본인인증, 서약 체크, 제출은 사람이 한다.

## 비슷한 프로젝트

2026년 11월에 확인했다. 필요에 따라 고른다.

| 프로젝트 | 여기와 같은 점 | 다른 점 |
|---|---|---|
| [qbeka/jev-job-search](https://github.com/qbeka/jev-job-search) | 제출 전 페이지에서 값을 전부 다시 읽는다. 값은 프로필에서 온다 | 탐색·지원·추적 전체 에이전트. 자체 Chrome 프로필. Greenhouse, Lever, Ashby 등, Workday는 진행 중 |
| [summitsingh/ai-job-pilot](https://github.com/summitsingh/ai-job-pilot) | 사실 파일에서 채우고 칸마다 검증, 사이트별 검증 수치 공개 | Greenhouse, Ashby, Lever, Workable용 고정 매퍼. Workday 없음 |
| [cyyecao-lappland/job-application-autofill](https://github.com/cyyecao-lappland/job-application-autofill) | 에이전트 스킬. 로그인한 브라우저에 CDP로 붙는다. 이력서 → JSON 프로필 먼저. `verify_form.py` | 중국 채용 사이트와 Edge 중심, 문서는 중국어 |
| [ShahaanK/workday-autopilot](https://github.com/ShahaanK/workday-autopilot) | 칸 종류별 Workday DOM 노트(`docs/WORKDAY_DOM.md`). Review에서 멈춘다 | Chrome 확장, Workday 전용, 답변 재사용 |
| [AhmadHassan-BTed/FormFilla](https://github.com/AhmadHassan-BTed/FormFilla) | 로컬 JSON 프로필, Workday / Greenhouse / Lever | 칸과 프로필 키를 자동으로 맞추는 Chrome 확장. 다시 읽는 단계 설명 없음 |
| [career-ops-hq/career-ops](https://github.com/career-ops-hq/career-ops), [ai-job-search-dev/ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) | 이력서로 프로필을 만들고 제출은 사람이 누른다 | 공고 탐색, 적합도 평가, 이력서 맞춤, 추적까지 하는 구직 전체 도구. 폼 입력은 일부다 |

칸을 알아서 짐작해 주는 확장이 필요하면 FormFilla나 workday-autopilot, 구직 전체를 돌릴 에이전트가 필요하면 career-ops나 jev-job-search를 쓴다. 넣을 값은 에이전트(나 사람)가 이미 알고 있고, 그 값이 폼에 들어가 저장된 걸 증명해야 할 때, 특히 한국 사이트라면 이 저장소를 쓴다.

## 주의

- `noleave.js`는 「저장 안 된 변경사항」 경고를 끈다. 저장하지 않은 입력이 경고 없이 사라질 수 있으니 넣으면 바로 임시저장한다.
- 사이트 구조는 바뀐다. `sites.md`의 날짜는 확인한 날이다.
- 각 사이트의 이용약관은 직접 확인한다. 이 저장소는 본인 지원서를 본인 브라우저에서 채우는 용도다.

## 라이선스

MIT

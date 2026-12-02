---
name: chrome-form-fill
description: "Use when filling a web form in the user's own logged-in Google Chrome and the saved values must be proven, especially Korean job-application sites (recruiter.co.kr, 한화, CJ, GS칼텍스, 두산, 풍산, pearbranch, Workday, SuccessFactors). Also when a value shows on screen but is gone after save or reload. Triggers: 지원서 채워줘, 지원서 입력, 폼 입력, 자소서 붙여넣기, 임시저장 확인, fill this application form, verify saved form values."
---

# chrome-form-fill

사용자가 로그인해 둔 Chrome 탭에 값을 넣고, 저장한 뒤 다시 읽어 원본과 대조한다. 새로고침 뒤 `MATCH`가 나온 칸만 저장된 칸이다. 「저장했습니다」 알림과 화면에 보이는 값은 증거로 치지 않는다.

`D`는 이 파일이 있는 폴더의 절대 경로다. 작업 파일(`values.json`, `fill.js`, `check.js`)은 `D` 밖 임시 폴더에 두고, 개인 정보가 들었으니 끝나면 지운다.

## 붙는 길 고르기

아래 절차의 `RUN` 자리에 둘 중 하나를 그대로 적는다. 셸 변수에 담아 `$RUN`으로 부르지 않는다(zsh는 변수 속 공백을 쪼개지 않아 명령을 못 찾는다).

| 상황 | `RUN` |
|---|---|
| macOS, 사용자가 평소 쓰는 Chrome | `zsh D/scripts/cjs.sh` |
| Windows·Linux, 또는 디버깅 포트로 띄운 Chrome | `python3 D/scripts/cdp.py` |

둘 다 `RUN '<js>' <URL 조각>` 또는 `RUN @file.js <URL 조각>` 꼴이다. URL에 조각이 든 첫 탭에서 JS를 돌려 반환값을 찍는다. 포트가 9222가 아니면 `cdp.py`와 `keytype.py`의 모든 호출 끝에 `--port N`을 붙인다.

- `cjs.sh`가 「AppleScript를 통한 자바스크립트 실행 기능이 꺼져 있습니다」를 내면 사용자에게 Chrome 메뉴 바 **보기 → 개발자 → Apple Events의 자바스크립트 허용**을 켜 달라고 한다. 직접 켜지 않는다.
- `cdp.py`가 `NO_CHROME`을 내면 사용자에게 README 「준비」의 명령으로 Chrome을 띄우고 그 창에서 로그인해 달라고 한다.
- `NO_TAB`이면 지원서 탭이 없거나 URL 조각이 틀렸다. 로그인과 지원서 화면 열기는 사용자가 한다.

## 절차

1. **훑기.** `RUN @D/scripts/scan.js <URL 조각>`. 줄마다 탭으로 나뉜 `셀렉터, 종류, 길이/한도, 현재 값, 라벨`이 나온다. select 줄은 끝에 `값=글자` 목록이 붙고, 종류가 `button`인 줄은 라벨 자리에 버튼 글자가 온다.
2. **값 파일.** `{"셀렉터": "값"}` JSON을 쓴다. 키는 1번이 준 셀렉터를 그대로, 값은 전부 문자열. select는 글자(`학사`)가 아니라 1번 목록의 값(`BA`)을 쓴다. 사용자가 준 값만 쓰고 비는 칸은 묻는다. 한도(`0/800`)를 넘는 본문은 넣기 전에 사용자에게 알린다.
3. **넣기.** `python3 D/scripts/formjs.py fill values.json > fill.js` 후 `RUN @fill.js <URL 조각>`. 모든 줄이 `OK`인지 본다.
4. **임시저장.** 1번의 `button` 줄에서 임시저장 버튼의 셀렉터를 찾아 `RUN 'document.querySelector("<셀렉터>").click()' <URL 조각>`. 클릭은 `null`(cjs.sh는 `missing value`)을 찍는데 정상이다. 최종 제출 버튼은 누르지 않는다. 그다음 `RUN @D/scripts/ok.js <URL 조각>`을 `no dialog`가 나올 때까지 되풀이해 확인창을 닫는다. 닫은 창의 문구가 `ok: ...`로 나오고, 보통 한두 번이면 끝난다. 다섯 번 넘게 `ok:`가 이어지면 멈추고 문구를 읽는다.
5. **새로고침.** `RUN 'window.stale=1;location.reload()' <URL 조각>`(반환값은 무시한다). 그다음 `RUN 'document.readyState==="complete"&&!window.stale' <URL 조각>`이 `true`를 낼 때까지 1초 간격으로 되풀이한다. 자동저장 사이트는 새로고침 전에 20~40초 기다린다.
6. **대조.** `python3 D/scripts/formjs.py check values.json > check.js` 후 `RUN @check.js <URL 조각>`.
7. **보고.** 6번의 출력을 칸별로 그대로 보여 준다. `MATCH`가 아닌 칸은 저장되지 않은 칸으로 보고한다.

여러 단계(탭)로 나뉜 지원서는 단계마다 1~6을 한다.

## 출력

| 줄 머리 | 뜻 | 다음 행동 |
|---|---|---|
| `OK` / `MATCH` | 길이가 같다 / 값이 같다 | 없음 |
| `LEN` | 넣은 직후 길이가 다르다 | maxlength, 자동 서식, select에 없는 값 |
| `DIFF` | 새로고침 뒤 값이 다르다 | 아래 「DIFF가 나오면」 |
| `MISSING` | 칸이 없다 | 단계가 맞는지 보고 다시 훑는다 |
| `MULTI n` | n칸이 걸려 건너뛰었다 | 1번의 셀렉터로 바꾼다 |
| `SKIP` | checkbox·radio·file 등 | 클릭으로 따로 처리하거나 사용자에게 넘긴다 |
| `ERR`, `JSERR` | 셀렉터나 JS 오류 | 메시지를 보고 고친다 |

## DIFF가 나오면

1. `grep -n '^## ' D/docs/sites.md`로 그 사이트 절이 있는지 보고, 있으면 그 절만 읽는다. 어느 칸이 JS 입력을 버리는지, 대신 무엇이 먹히는지 적혀 있다.
2. 없으면 그 칸만 실제 키 이벤트로 친다. 디버깅 포트로 띄운 Chrome이면 `python3 D/scripts/keytype.py '<셀렉터>' '<값>' <URL 조각>`(긴 값은 `@text.txt`). `TYPED 11/11 ...`처럼 두 숫자가 같아야 한다. `cjs.sh` 경로에는 이 헬퍼가 없으니 `D/docs/method.md` 2절을 보거나 그 칸을 사용자에게 넘긴다.
3. 다시 4~6번을 한다. 그래도 `DIFF`면 그 칸은 사용자가 직접 넣도록 넘긴다.

같은 명령이 두 번 실패하면 `sites.md` 맨 위 「막혔을 때 먼저 볼 것」을 본다(탭이 여럿, 가려진 클릭, iframe).

## 사람이 하는 일

비밀번호 입력, 본인인증, 서약·동의 체크, 최종 제출. 이 스킬은 채우고 임시저장한 뒤 대조하는 데까지만 한다.

## 더 읽을 것

- `docs/method.md`: 드롭다운, 파일 업로드, 격리 월드, 세션 만료 등 절차의 세부.
- `docs/profile.md`: 이력서 파일에서 `values.json`을 만드는 길.
- `demo/form.html`: 실제 사이트 전에 헬퍼가 붙는지 확인하는 연습용 폼.

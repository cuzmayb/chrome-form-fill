# 입력 절차

지원서 칸에 값을 넣고, 서버에 실제로 저장됐는지 다시 읽어 확인하는 순서다. 0절은 macOS 전용이고, Windows·Linux는 4절(`scripts/cdp.py`)을 쓴다. 1~3절은 둘 다 같다.

## 0. 사용자 Chrome에 AppleScript로 JS를 넣는다 (1순위)

사용자가 이미 로그인한 실제 Chrome 탭을 그대로 쓴다. 스크린샷 없이 텍스트만 오가서 빠르고, 로그인을 다시 할 별도 프로필도 필요 없다.

- **한 번 켜 둘 것:** Chrome 메뉴 바 **보기 → 개발자 → Apple Events의 자바스크립트 허용**. `chrome://settings`에는 이 항목이 없다. 꺼져 있으면 osascript가 「AppleScript를 통한 자바스크립트 실행 기능이 꺼져 있습니다」를 낸다.
- **헬퍼:** `scripts/cjs.sh '<js>' <URL 조각>` 또는 `scripts/cjs.sh @file.js <URL 조각>`. URL에 조각이 든 첫 탭에서 실행하고 반환값을 찍는다. 탭이 없으면 `NO_TAB`, JS가 예외를 던지면 `JSERR: ...`.
- **확인창 닫기:** `scripts/cjs.sh @scripts/ok.js <URL 조각>`. 화면에 뜬 레이어 대화상자(「하시겠습니까/했습니다/필수 항목」 문구) 옆 「확인」을 누르고 문구를 돌려준다. 없으면 `no dialog`. Workday·SuccessFactors는 자체 모달 컴포넌트를 쓰는 경우가 많으니 `sites.md`의 그 절을 먼저 본다.
- **「사이트에서 나가시겠습니까?」(beforeunload)는 cjs.sh가 매 호출마다 끈다.** AppleScript JS는 격리 월드에서 돌아 페이지 리스너를 뗄 수 없다. 그래서 `noleave.js`가 `<script>`를 페이지 월드(같은 출처 iframe 포함)에 심어 `BeforeUnloadEvent.preventDefault`·`returnValue`와 `onbeforeunload`를 무력화한다. 격리 월드에서 capture 리스너 + `stopImmediatePropagation`을 거는 방식은 먹히지 않았다. `noleave BLOCKED (CSP)`가 나오면 그 사이트는 막을 수 없다.
- **격리 월드라 페이지 전역이 안 보인다.** `window.jQuery`는 undefined다. 이벤트는 네이티브로 쏜다. `input`·`change`·`keyup`, 포커스 연동은 `FocusEvent('focusin'/'focusout')`, 검색창은 `KeyboardEvent('keydown',{key:'Enter',keyCode:13})`. 페이지 함수를 꼭 불러야 하면 `<script>`를 심고 결과를 `document.body.dataset.x`로 받는다.
- **긴 본문은 파일로 넘긴다.** 셸 따옴표로 한글 본문을 직접 넣으면 따옴표·개행에서 깨진다. `scripts/formjs.py fill values.json > fill.js` 후 `cjs.sh @fill.js <URL 조각>`.
- **파일 업로드(증명사진 등)도 된다.** base64를 JS에 넣어 `new File([bytes], name)` → `DataTransfer` → `input[type=file].files = dt.files` → `change`. 미리보기 `img.naturalWidth`로 올라갔는지 본다. shadow DOM 안의 파일 칸은 `sites.md` SuccessFactors 절.
- **결과는 짧게 돌려받는다.** `document.body.innerText`를 통째로 찍으면 국적 select 같은 목록이 수천 줄 딸려 온다. 필요한 칸 이름과 값만 `map`해서 `join`한다.

## 1. 칸을 식별한다: 라벨로 인덱스를 뽑고 그 인덱스로 쓴다

먼저 `scripts/scan.js`를 돌린다(`cjs.sh @scripts/scan.js <URL 조각>`). 보이는 input·textarea·select마다 그 칸 하나만 가리키는 셀렉터, 종류, 길이/한도, 현재 값 앞 20자, 라벨을 탭으로 나눠 한 줄씩 준다. select 줄 끝에는 `값=글자` 목록이 붙고(12개까지), 보이는 버튼도 종류 `button`으로 나온다. 그 셀렉터를 `values.json`의 키로 쓰고, select에는 글자가 아닌 값을 넣는다. 같은 출처 iframe 안의 칸과 shadow DOM 안의 칸은 훑지 못하고, 래퍼가 특이한 사이트는 라벨이 빈다. 그럴 때는 아래처럼 직접 훑는다.

SPA 폼은 `id`·`name`이 `input-45`처럼 매번 바뀐다. 한 번 스캔해 **라벨 → 인덱스 표**를 만들고 그걸로 쓴다. Workday는 예외로 `data-automation-id`가 고정이라 그걸 잡는 게 가장 낫다.

```js
JSON.stringify([...document.querySelectorAll('input')].map((e,i)=>{
  const w = e.closest('.v-input');               // Vuetify 예시. 사이트마다 래퍼가 다르다
  return [i, e.value, w ? (w.innerText||'').split('\n').filter(s=>s.trim())[0] : '', e.type, e.readOnly];
}))
```

- 드롭다운은 흔히 **보이는 readOnly text 칸 + 뒤따르는 hidden 칸** 한 쌍이다. 실제 값은 hidden 쪽에 있다.
- 자소서 textarea 앞에 수상·연구실적 같은 다른 textarea가 끼어 있는 사이트가 많다. **문항 글자 한도와 길이로 짝을 확인**한 뒤 쓴다.

## 2. 값 주입: native setter + input/change/blur

React·Vue는 `el.value = v`만으로는 내부 상태가 안 바뀌는 경우가 있다. 프로토타입의 setter를 직접 부른다.

```js
const set = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set;
ta.focus(); set.call(ta, text);
ta.dispatchEvent(new Event('input',  {bubbles:true}));
ta.dispatchEvent(new Event('change', {bubbles:true}));
ta.blur();
return ta.value.length;      // 기대 길이와 즉시 대조
```

- **같은 값을 다시 넣으면 React가 변경으로 보지 않는다.** `""`을 넣고 `input`을 쏜 뒤 새 값을 넣는다.
- **텍스트 칸은 한 번의 eval로 전부 넣는다.** 칸마다 왕복하면 느리고 중간에 세션이 끊기면 다 날아간다. 따로 치는 건 클릭이 필요한 것뿐이다(드롭다운, 주소 팝업, 파일, 라디오).
- **JS 이벤트로는 서버에 안 붙는 섹션이 있다.** 「저장했습니다」가 떠도 새로고침하면 빈다. 그런 칸은 실제 키 입력으로 넣는다. CDP 경로면 `python scripts/keytype.py '<셀렉터>' '<값>' <URL 조각>`이 칸을 비우고 글자마다 `Input.dispatchKeyEvent`를 보낸다. AppleScript 경로면 칸에 포커스를 두고 System Events `keystroke`를 쓰고, Playwright면 `pressSequentially`다. 어느 칸이 그런지는 `sites.md`에 사이트별로 적었다.

## 3. 저장하고 반드시 다시 읽어 대조한다

이 절차의 목적이 여기 있다. 「저장되었습니다」 알림은 저장의 증거가 아니다.

1. 넣자마자 **임시저장**을 누르고 확인창을 닫는다(`ok.js`, 두 번 뜨는 사이트가 많다).
2. 같은 URL로 다시 연다(또는 새 탭). 자동저장 사이트는 20~40초 기다린다. 스크립트로 새로고침할 때는 `window.stale=1;location.reload()` 뒤에 `document.readyState==="complete"&&!window.stale`이 `true`가 될 때까지 기다린다. `readyState`만 보면 아직 안 넘어간 옛 문서를 읽는다.
3. `formjs.py check values.json`으로 만든 JS를 돌려 칸마다 `MATCH`/`DIFF`를 받는다. 눈이 아니라 코드로 비교한다. `MULTI`·`SKIP`·`MISSING`으로 건너뛴 칸은 대조되지 않은 칸이다(README 「출력 읽기」).
4. 화면 글자수 카운터(`0/800`)는 격리 월드 입력에 반응하지 않을 수 있어 믿지 않는다.
5. **이력서·커버레터 PDF를 올리는 업로드형 지원서는 마지막 Review 화면에서 확인한다.** SuccessFactors에서 중간 단계에는 이력서가 안 보였는데 Review에는 두 파일이 다 있었다.

## 4. CDP 경로: Windows, Linux, 또는 AppleScript를 못 쓰는 macOS

디버깅 포트와 전용 프로필 폴더로 Chrome을 띄우고, 로그인은 사용자가 그 창에서 한다. Chrome 136+는 기본 프로필에서 포트를 무시하므로 별도 `--user-data-dir`가 필수다. 같은 폴더를 다시 쓰면 로그인이 남는다.

```bat
:: Windows
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir=%USERPROFILE%\chrome-apply
```

```bash
# macOS
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222 --user-data-dir="$HOME/chrome-apply"
# Linux
google-chrome --remote-debugging-port=9222 --user-data-dir="$HOME/chrome-apply"
```

그다음 `python scripts/cdp.py @fill.js <URL 조각>`이 `cjs.sh`와 같은 일을 한다.

- `cdp.py`도 `cjs.sh`처럼 `noleave.js`와 confirm/alert 덮어쓰기를 먼저 돌린다. CDP는 **페이지 월드**에서 실행하므로 AppleScript와 달리 페이지가 직접 부르는 alert까지 막히고, `jQuery` 같은 페이지 전역도 보인다.
- JS는 `@file.js`로 넘긴다. Windows `cmd`에는 `$(cat ...)`가 없고 명령줄은 3만 2천 자 안팎에서 잘린다.
- `websocket.create_connection(..., suppress_origin=True)`가 필요하다. 빠지면 Chrome이 403을 낸다.
- 디버깅 포트는 내 컴퓨터의 어느 프로그램이든 이 브라우저를 조작하고 쿠키를 읽게 한다. 끝나면 이 Chrome을 닫고, 이 프로필로 평소 웹을 보지 않는다.

## 공통 함정

- **알림창이 이미 떠 있으면 AppleScript JS가 안 들어간다**(AppleEvent -1712 타임아웃). cjs.sh가 confirm/alert를 미리 덮어쓰지만, 이미 떠 있으면 사람이 「확인」을 한 번 눌러야 한다. 덮어쓰기는 격리 월드라 페이지가 직접 부르는 `alert`는 못 막는 사이트도 있다(`sites.md` CJ 절).
- **세션은 대개 30분~2시간에 만료된다.** 헤더에 「연장」 버튼이 있으면 긴 작업 전에 누른다. 만료 뒤 저장은 조용히 실패한다. 맥이 잠든 뒤에도 같다.
- **Chrome 창이 최소화돼 있으면 실제 키 입력이 버려진다.** `document.hasFocus()`가 true여야 한다. 다른 앱이 포커스를 뺏어도 같다.
- **로그인 전에 지원서 URL로 직행하면 「접근할 수 없는 공고」로 튕긴다.** 로그인 → 마이페이지 → 「지원서 수정」으로 들어간다.
- **첨부 파일명은 영문으로 만든다.** 한글 파일명을 거부하는 사이트가 있다. `First_Last_Resume_<회사>.pdf` 같은 꼴은 지금까지 본 곳에서 다 됐다.
- **재사용한 문서 틀에는 머리글이 남아 있다.** 채용 대행사에서 받은 이력서 `.docx`에는 그 회사 로고가 머리글에 남아 있을 수 있다. 새 PDF를 뽑기 전에 머리글·바닥글 그림을 지운다.
- **「저장」과 「제출」은 다르다.** 저장만 하고 제출 버튼을 안 누르면 지원이 안 된 것이다.

## 하지 않는 것

- 비밀번호 입력, 본인인증, 서약 체크, 최종 제출은 사람이 한다. 이 도구의 범위는 칸을 채우고 임시저장한 뒤 대조하는 데까지다.
- 자격증명을 스크립트나 노트에 적지 않는다.

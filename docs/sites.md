# 사이트별 함정 (실측)

2026년 9~11월에 실제 지원서를 채우며 확인한 것들이다. 사이트가 개편되면 틀릴 수 있다. 날짜는 확인한 날.

목차는 `grep -n '^## ' docs/sites.md`로 본다.

## 막혔을 때 먼저 볼 것

같은 명령이 두 번 실패하면 세 번째를 하지 말고 아래 셋부터 의심한다.

1. **탭이 여러 개다.** 사람이 로그인한 탭과 스크립트가 붙은 탭이 다르다. 로그인 여부는 「로그아웃」 요소가 있는지로만 판정한다(`a[href*=logout]`).
2. **클릭이 다른 요소에 가려진다.** 닫힌 줄 알았던 레이어 대화상자가 `offsetParent === null`인 채로 좌표를 덮고 있는 경우가 많다. 확인을 눌러 비우거나 `el.click()`을 JS로 부른다.
3. **iframe이다.** 같은 출처면 `iframe.contentDocument`로 들어가고, 다른 출처(카카오 우편번호 등)면 좌표 클릭이나 실제 키 입력밖에 없다. shadow DOM(SuccessFactors 등)이면 `shadowRoot`를 재귀로 걸어 찾는다.

## recruiter.co.kr (MRS2, 현대로템·HD현대 계열 등)

- 지원서 화면 `/mrs2/applicant/resume/writeResume`. 탭 5개(기본정보 / 학력·연구·경력 / 어학·자격·기타 / 자기소개서 / 최종제출).
- 「지원서 수정」은 이메일·이름·비밀번호를 다시 받는다. 공고 페이지 로그인과 별개다.
- **textarea 저장이 경로에 따라 갈린다.** CDP native setter로 넣으면 「저장했습니다」가 떠도 새로고침하면 옛 값으로 돌아갔다. AppleScript JS(`cjs.sh`)에서 `value=` + input/change는 저장이 붙었다(2026-09-27). AppleScript 경로를 먼저 쓴다.
- **「다음」은 `button[type=submit][data-step]`이다.** 탭 버튼으로는 저장 전 단계를 못 건너뛴다. 「저장하시겠습니까?」 → 「저장했습니다」 두 번 닫는다.
- **증명사진이 필수다.** 없으면 다음 버튼이 조용히 `pictureFile`로 포커스만 옮긴다. `input[type=file][data-type=photo]`에 DataTransfer로 넣는다. `[name=pictureFile]`은 hidden text다.
- **날짜는 `YYYY.MM.DD`.** 틀리면 저장 때 비워지고 그 칸으로 포커스가 간다. 다음을 눌렀는데 단계가 안 바뀌면 `document.activeElement.name`부터 본다.
- **연동 칸(`data-rel-id`)은 원본 칸의 포커스 이벤트로만 풀린다.** 전공을 골라도 주전공·주야 라디오가 disabled로 남아 「필수 항목」이 뜬다. 원본 input에 `focusin` → `focusout`을 쏜다. `disabled`를 직접 벗기면 그 칸은 전송에서 빠진다.
- **검색형 칸(학교·전공·자격증):** 같은 박스의 `input[type=search]`에 값 → Enter keydown → `.searchResultList button[data-code="<코드>"]` click. 연동이 안 풀리면 위 focus 이벤트를 같이 쏜다.
- **삭제는 `data-loopname`으로 짚는다.** `button[data-button=removeCollege][data-loopname=graduateSchool]`처럼. 상위 요소에서 첫 「삭제」를 찾으면 엉뚱한 학력 블록(대학교)이 지워진다(실제 사고).
- **서버 검증에 한 번 실패하면 저장 잠금이 안 풀린다.** 다음을 눌러도 대화상자조차 안 뜬다. 새로고침하고 그 단계를 다시 채운다. 채우기를 한 스크립트로 묶어 두면 금방이다.
- 대화상자는 `#wrapDialog` 하나를 재사용한다. 확인을 눌러 비운 뒤 다음 동작을 한다.
- 공고 본문은 통째로 이미지 한 장인 경우가 많다. `img[src*="/upload/"]`를 받아 잘라 읽는다.
- HD현대 계열 `recruit.hd.com`의 「지원하기」는 새 탭을 연다. 자동화 브라우저에서는 `window.open`을 가로채 URL을 뽑는다(`hd.recruiter.co.kr/app/applicant/registResume?jobnoticeSn=<번호>&systemKindCode=MRS2`).

## hanwhain.com (한화그룹 통합 채용, Vuetify 2)

- 계열사 채용 사이트가 안내 페이지이고 실제 지원은 `www.hanwhain.com`에서 하는 경우가 있다.
- 세션 1시간 30분, 헤더 「연장」.
- 텍스트는 `.v-input`을 라벨로 찾아 native setter + input/change/blur. **단 수상 섹션은 이 방법이 서버에 안 붙는다.** 새로고침하면 빈다. 필드를 실제로 클릭하고 키보드로 쳐야 한다.
- 검색 다이얼로그(학교·전공·자격·어학)는 입력 후 `button.icon-search`를 눌러야 결과가 나온다. Enter·input 이벤트로는 「검색 결과가 없습니다」. 바로 옆 `?` 버튼을 누르면 안내창이 떠서 막히니 클래스로 짚는다.
- 어학은 2단이다. 언어를 먼저 골라야 시험 목록이 뜨고, 언어를 바꾸려면 다이얼로그를 닫았다 열어야 초기화된다.
- 날짜 피커: 닫힌 피커가 DOM에 남아 있다. 열린 것은 `[class*=menu__content]` 중 `offsetParent`가 있는 하나뿐이다. 헤더 화살표 클릭 사이 0.6초 이상 쉰다.
- 우편번호(카카오 위젯, 다른 출처 iframe)를 고르면 **휴대폰 번호와 상세주소가 지워진다.** 다시 넣는다.
- 자소서 textarea는 `querySelectorAll('textarea')`의 뒤쪽 N개다. 앞쪽은 수상 내용·연구실적이다.

## recruit-hanwhaocean.com (한화오션, Greeting / Zag.js)

- **탭이 가려지면 드롭다운·검색 목록이 안 그려진다.** Zag.js가 rAF·타이머로 그리는데 Chrome이 가려진 탭을 멈춘다. 사용자 Chrome에서는 탭을 앞에 둬야 하고, 아니면 처음부터 Playwright로 한다(백그라운드 절전이 꺼진 채로 뜬다).
- 필드는 `name`으로 잡는다(`basicInformation.*`, `educationalBackground.universities.0.*` 등). 선택 칸은 `button[name]` 클릭 → `[data-part=item][id^="select:"]` 텍스트 일치 클릭. 검색 칸(`role=combobox`)은 실제 타이핑 → `[id^="combobox:"]` 클릭. JS로 value만 넣으면 대학교 목록이 안 떴다.
- 날짜는 trigger 버튼 → `<id에서 :trigger 뺀 것>:content` 안 input에 `2022. 01` / `2026. 02. 28` 형식 → Enter.
- 토글(주간·학사 등)은 `[data-part=item][id^="toggle-group"]`의 id 끝(`:DAYTIME`, `:BACHELORS_DEGREE`)으로 고른다.
- 「주소 찾기」 팝업은 스크립트 클릭으로 안 열린다. 읽기전용 우편번호·주소 칸에 값을 직접 넣어도 저장됐다.
- 자동저장은 수십 초 늦게 붙는다. 20~40초 뒤 새 탭으로 같은 URL을 열어 대조한다. 중간 값이 보이면 한 번 더 기다린다.
- 자소서 칸 `textarea[name^='coverLetter.customAttributeAnswers']`. 같은 값 재입력은 `""` 먼저.
- 확인용 탭을 URL 조각으로 닫으면 원래 탭까지 잡힐 수 있다. 탭 목록을 먼저 찍는다.

## recruit.cj.net (CJ그룹, 구형 .fo)

- 1단계 임시저장 → 「다음단계」 → 2단계 자소서. **문항은 2단계에서야 보인다.** 30분 미입력 시 로그아웃.
- 지원 분야는 `zz_jo_com_fr` → `zz_job_cd_fr`(change 뒤 지역 목록이 채워진다) → `zz_location_fr` 순으로 change를 쏜다.
- 학력 필드는 고교[0]·대학[1]로 같은 name이 두 벌이다. **학점 만점 select를 바꾸면 평점이 지워진다.** 만점 먼저.
- 학교·전공·자격은 읽기전용 + `button[data-iframe-url]` 검색 팝업(같은 출처 iframe). 목록에 없는 전공은 팝업의 `direct_dtl_nm` + 「적용」으로 직접입력.
- **alert/confirm은 페이지 월드에서 덮어써야 한다.** cjs.sh의 덮어쓰기는 격리 월드라 안 먹는다. `<script>`를 심고 메시지를 `documentElement` 속성에 적게 해서 읽는다. 저장 성공 시 페이지가 새로고침돼 속성이 사라진다.
- 「미리보기」 인쇄 PDF는 글꼴 인코딩이 깨져 텍스트 추출이 안 된다. 대조는 OCR로.

## recruit.gscaltex.com (GS칼텍스, 구형 .do + jQuery)

- 탭 이동 `doAction('tab01', N)`. 페이지가 통째로 다시 로드된다.
- 저장 `ApplyXxx.doAction('save01')` → confirm → ajax → alert. **네이티브 alert가 탭을 멈춘다.** 페이지마다 confirm/alert를 먼저 덮어쓰고 함수를 직접 부른다.
- 행 추가형(활동·프로젝트·교육·수상)은 `doAction('add')`로 행을 만든 뒤 `tr` 순서대로 채운다. 글자 한도가 짧다(활동명·내용 60, 수상 내역 100 등).
- 자격 검색 팝업은 열지 않는다(ModalUtil이 탭을 멈춘다). 팝업이 부르는 ajax(`Apply_search_pop`)를 직접 불러 코드를 받아 숨은 필드에 넣는다.

## career.doosan.com (㈜두산, 구형 JSP)

- 진입은 `/dsp/sv/VoltInfoForm.jsp`. 메인의 「바로가기」는 로그인 리다이렉트로 튕긴다.
- 저장/이동은 `onSaveBtn('N'|'Y'|'P')`. alert를 배열로 후킹하고 함수를 직접 부른다.
- 학교·전공·자격은 레이어 팝업 iframe `#iframePopUp`. 항목은 `doSelect(코드,이름)` a 태그를 click. 목록에 없으면 「직접입력」 체크 → `etcNm`.
- **영문 이름에 공백을 넣으면 검증에 걸린다.** 성과 이름을 붙여 쓴다.
- OPIc 등급 칸은 실제 OPIc 서버와 수험번호·응시일을 대조해야 열린다.
- 에세이는 한 번에 한 문항만 폼에 실린다. textarea가 아니라 `document.forms[0].ESS_CONTS`에 넣고 input·change·keyup.
- 마지막 에세이 저장 때 확인사항 화면으로 튄다. `changePage('/dsp/sc/ApplyRecList.jsp')` → 「수정」 onclick으로 재진입한다. 에세이 JSP를 URL로 직접 열면 「시스템 오류」.
- **글자수를 공백 0.5자로 센다.** 한도 판정은 사이트 카운터 기준.
- 제출 뒤 Biodata Survey(약 1시간)까지 해야 완료다.

## join.poongsan.co.kr (풍산그룹, JADE)

- 지원 분야 `applyfirstidx` → `firstdetailbusinessidx` → `hopeareaidx`. 병역 날짜 `YYYY-MM-DD`.
- 학력·어학·자격·활동은 칸을 채우고 섹션의 「입력」을 눌러 목록 행을 만든다.
- **학교·전공 검색은 `window.open` 팝업이라 스크립트로 안 열린다.** 팝업이 부르는 API를 직접 부른다. `POST /_ajax/popup/commons/resultUniversity.aspx` → `idx|이름`을 `#universityidx`·`#universityname`에, `POST /_ajax/popup/commons/resultMajor.aspx` → `#majoridx`·`#major`에.
- 자소서 `sfcontents<id>`, 카운터 `charcount<id>`(줄바꿈 포함). 중간저장 `#btnTempSaveResume`.
- 제출본 조회 화면은 답변이 스크롤 상자라 브라우저 인쇄로 뽑으면 본문이 잘린다.

## apply.pearbranch.com (Vuetify SPA, 이수그룹 등)

- 세션 30분. 연장 버튼은 JS `button.click()`만 먹었다.
- 기본·병역·자소서는 blur 때 자동 저장, 학력·자격·어학·경력은 행별 저장 버튼.
- 날짜: 생년월일 `YYYY-MM-DD`, 나머지는 `YYYY-MM`. 틀리면 「YYYYMM 형식으로」.
- 드롭다운(v-select/v-autocomplete)은 래퍼의 `__vue__`로 고른다: `w.__vue__.selectItem(item); w.__vue__.isMenuActive=false`. 늦게 로드되는 하위 목록은 0.5초 기다린다.
- 라디오는 `input.click()`이 엉뚱한 것을 찍는다. 라벨 wrapper를 클릭한다.
- 검색형 자동완성은 입력 → 2초 → menuitem 클릭. 없으면 「직접입력」 칩.
- 사진 업로드는 API 200이 떨어져도 화면에 반영이 안 됐다. 사람이 직접 올리는 편이 확실하다.

## Workday (*.myworkdayjobs.com, 2026-11-20)

- 드롭다운(`button[aria-haspopup]`) → `[role=option]` / `[data-automation-id=promptOption]` 클릭. **여러 칸을 연달아 열면 선택이 엉뚱한 칸에 들어간다.** 칸마다 `document.body.click()`으로 닫고, 넣은 뒤 그 칸 `innerText`로 바로 대조한다.
- 날짜 칸(`dateSection*-input`, 0×0 spinbutton)은 JS 값 주입이 화면에만 바뀌고 저장되지 않는다. 빈 칸은 Year 입력에 포커스 → System Events `keystroke "20270101"`. **이미 값이 있는 칸은 키 입력도 안 먹는다.** `dateIcon`에 mousedown/mouseup/click으로 달력을 열고 `datePickerDay`를 같은 방식으로 누른다.
  - **다른 보고:** [workday-autopilot의 DOM 노트](https://github.com/ShahaanK/workday-autopilot/blob/main/docs/WORKDAY_DOM.md)는 **연도를 먼저 넣고 월 칸을 id로 다시 찾은 뒤** native setter + `input`/`change`/`blur`를 쓰면 저장됐다고 한다. 여기서는 아직 안 해 봤다. 테넌트나 순서에 따라 다를 수 있으니 키 입력 전에 먼저 시도하고, 된 테넌트를 적는다.
- 키 입력이 안 먹으면 Chrome 창이 최소화됐는지부터 본다(`osascript -e 'tell application "Google Chrome" to get minimized of window 1'`). `document.hasFocus()`가 true여야 한다. 포커스를 뺏는 앱(렌더용으로 띄운 Word 등)은 닫는다.
- 파일은 `input[type=file]`에 DataTransfer로 넣고 `change`. 교체는 `[data-automation-id=delete-file]`을 먼저 누르고 목록(`file-upload-item-name`)으로 확인한다. 같은 이름이 둘 보이면 앞쪽이 옛 파일이다.
- 저장 안 한 페이지에서 Back을 누르면 「Discard Application?」이 뜬다. 지원서 전체가 날아갈 수 있다. Continue로 닫고 먼저 저장한다.
- 맥이 잠든 뒤에는 「Something went wrong」 상태가 되고 그때 누른 저장은 반영되지 않는다. 새로고침(사람이 다시 로그인) 후 단계마다 다시 읽어 대조한다.
- 어학 수준 척도가 테넌트마다 다르다(3단계, 5단계). 고르기 전에 선택지를 읽는다.

## SuccessFactors (career*.successfactors.*, 2026-11-20)

- 버튼·파일 칸이 UI5 웹 컴포넌트 shadow DOM 안에 있다. `input[type=file]`은 Browse 버튼(`ui5-button-xweb-dynamic-content`)의 shadowRoot 안이라 `e.shadowRoot`를 재귀로 걸어 찾는다. 1단계는 이력서를 올려야 Next가 켜진다.
- 자동완성은 글자를 쳐서 목록을 띄우고 popover shadow DOM의 `[role=option]`을 누른다. 일치가 없을 때 이전 popover의 option이 남아 엉뚱한 값이 들어간다. 칸마다 바로 읽어 대조한다.
- 도 이름은 옛 로마자 표기다(경기 = `Kyonggi-do`).
- 업로드한 파일이 중간 단계에는 안 보일 수 있다. 마지막 Review 화면에서 확인한다.

## 잡코리아 공고 읽기

- 상세요강 iframe `GI_Read_Comt_Ifrm?Gno=<번호>`를 직접 열면 텍스트로 읽힌다.
- 「기업 채용 홈페이지 바로가기」 href의 `home=` 파라미터가 실제 지원 사이트다.

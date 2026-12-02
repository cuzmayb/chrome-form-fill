#!/bin/zsh
# 이미 로그인해 둔 Google Chrome 탭에서 JS를 돌리고 반환값을 stdout으로 찍는다.
# 전제: Chrome 메뉴 바 > 보기 > 개발자 > "Apple Events의 자바스크립트 허용" 켜기 (설정 페이지에는 없다)
# usage: cjs.sh '<js 표현식>' <URL 부분문자열>
#        cjs.sh @fill.js <URL 부분문자열>     # JS를 파일에서 읽는다
#
# 매 호출 앞에 noleave.js를 붙여 beforeunload("사이트에서 나가시겠습니까?") 창을 막고,
# confirm/alert를 덮어써 확인창이 AppleEvent를 멈추지 않게 한다.
# 대가: 저장 안 된 입력이 경고 없이 사라질 수 있다. 넣으면 임시저장부터 하고 다시 읽어 대조한다.
# JS가 예외를 던지면 "JSERR: ..."를 찍는다. 탭이 없으면 NO_TAB.
if [[ -z "$1" || -z "$2" ]]; then print -u2 "usage: ${0:t} '<js>'|@file.js <URL 부분문자열>"; exit 2; fi
src="$1"
if [[ "$src" == @* ]]; then src="$(<"${src#@}")" || exit 2; fi
js="$(<"${0:A:h}/noleave.js");window.confirm=()=>true;window.alert=()=>{};try{$src
}catch(e){'JSERR: '+e}"
match="$2"
osascript - "$js" "$match" <<'OSA'
on run argv
set js to item 1 of argv
set m to item 2 of argv
tell application "Google Chrome"
repeat with w in windows
repeat with t in tabs of w
if URL of t contains m then return (execute t javascript js)
end repeat
end repeat
end tell
return "NO_TAB"
end run
OSA

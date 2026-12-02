(()=>{
// 보이는 입력 칸과 버튼을 훑어 values.json에 쓸 셀렉터를 뽑는다. 줄마다 탭으로 나눈 칸:
//   셀렉터, 종류, 현재길이/최대길이, 현재값 앞 20자, 라벨, (select만) 고를 수 있는 값=글자
// 버튼은 종류가 button이고 라벨 자리에 버튼 글자가 온다(임시저장 버튼을 찾을 때 쓴다).
// 셀렉터는 그 칸 하나만 가리킨다(id → name → 위치 경로 순). SPA는 id가 로드마다 바뀌니 쓰기 직전에 다시 훑는다.
const one=s=>{try{return document.querySelectorAll(s).length===1}catch(e){return false}};
const sel=e=>{
  const t=e.tagName.toLowerCase();
  if(e.id&&one("#"+CSS.escape(e.id)))return "#"+CSS.escape(e.id);
  if(e.name){const s=t+'[name="'+e.name.replace(/["\\]/g,"\\$&")+'"]';if(one(s))return s}
  const p=[];let n=e;
  for(;n&&n!==document.body;n=n.parentElement){
    if(n!==e&&n.id&&one("#"+CSS.escape(n.id))){p.unshift("#"+CSS.escape(n.id));break}
    let i=1;for(let b=n.previousElementSibling;b;b=b.previousElementSibling)if(b.tagName===n.tagName)i++;
    p.unshift(n.tagName.toLowerCase()+":nth-of-type("+i+")")}
  if(n===document.body)p.unshift("body");
  return p.join(">")};
const text=n=>n?(n.innerText||n.textContent||"").trim().split("\n")[0].trim():"";
const label=e=>{
  const row=e.closest("tr"),dd=e.closest("dd");
  return text(e.id&&document.querySelector('label[for="'+CSS.escape(e.id)+'"]'))||text(e.closest("label"))
    ||e.getAttribute("aria-label")
    ||text(row&&row.querySelector("th"))||text(dd&&dd.previousElementSibling)
    ||text(e.closest(".v-input,.form-group,.field"))||e.placeholder||e.title||""};
const BTN=/^(submit|button|reset|image)$/,out=[];
for(const e of document.querySelectorAll("input,textarea,select")){
  if(e.type==="hidden"||BTN.test(e.type)||!e.offsetParent)continue;
  const tick=/^(checkbox|radio)$/.test(e.type),v=tick?(e.checked?"[x]":"[ ]"):String(e.value);
  const row=[sel(e),e.tagName==="INPUT"?e.type:e.tagName.toLowerCase(),
    tick?"-":v.length+"/"+(e.maxLength>0?e.maxLength:"-"),JSON.stringify(v.slice(0,20)),label(e).slice(0,40)];
  if(e.tagName==="SELECT"){const o=[...e.options];
    row.push(o.slice(0,12).map(x=>x.value+"="+x.text.trim()).join("|")+(o.length>12?"|…+"+(o.length-12):""))}
  out.push(row.join("\t"))}
const btns=[...document.querySelectorAll("button,input,a[role=button]")]
  .filter(e=>e.offsetParent&&(e.tagName!=="INPUT"||BTN.test(e.type)))
  .map(e=>[e,(e.tagName==="INPUT"?e.value:text(e))||e.getAttribute("aria-label")||""])
  .filter(([,t])=>t&&t.length<=30).slice(0,40);
for(const[e,t]of btns)out.push([sel(e),"button","-",'""',t].join("\t"));
return out.length?out.join("\n"):"no fields"})()

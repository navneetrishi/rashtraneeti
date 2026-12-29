/* Elections pages: language switch, polling silence, map, charts, seat table and the readers' vote. Pages come from pipeline/elections.py. */
(()=>{
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)], B=document.body.dataset, root=document.documentElement;
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>"&#"+c.charCodeAt(0)+";");
const store={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
const en=()=>root.classList.contains("en"), L=(h,e)=>en()?e:h;
const redraw=[];
function lang(k){root.classList.toggle("en",k==="en");root.lang=k;$$("[data-lang]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.lang===k));redraw.forEach(f=>f())}
$$("[data-lang]").forEach(b=>b.addEventListener("click",()=>{store.set("rn-lang",b.dataset.lang);lang(b.dataset.lang)}));

/* ---- movement: bars grow, dots appear and numbers count up when they come on screen */
const MO=root.classList.contains("mo");window.nwMove=1;
const tween=(ms,f,done)=>{let t0;const go=t=>{t0??=t;const x=Math.min(1,(t-t0)/ms);f(1-(1-x)**3);x<1?requestAnimationFrame(go):done&&done()};requestAnimationFrame(go)};
function countUp(b){
  if(b.dataset.run||b.children.length) return;
  const full=b.textContent, m=/^([\d,]+(?:\.\d+)?)(%?)$/.exec(full);if(!m) return;
  const v=+m[1].replace(/,/g,""), d=(m[1].split(".")[1]||"").length;
  b.dataset.run=1;b.style.minWidth=b.offsetWidth+"px";b.style.textAlign="right";
  tween(1000,x=>{b.textContent=(v*x).toLocaleString("en-IN",{minimumFractionDigits:d,maximumFractionDigits:d})+m[2]},()=>{b.textContent=full;b.style.minWidth=b.style.textAlign="";delete b.dataset.run});
}
const io=MO&&new IntersectionObserver(l=>l.forEach(e=>{if(!e.isIntersecting) return;const t=e.target;io.unobserve(t);t.classList.add("in");if(t.matches(".bars.big,.score")) $$("b",t).forEach(countUp);t.dispatchEvent(new Event("seen"))}),{rootMargin:"0px 0px -8% 0px"});
const watch=(r=document)=>{if(MO) $$(".bars,.stack,.ranges,.score,.strip,.verdict,#hemi svg,#flow svg",r).forEach(x=>{if(!x.classList.contains("in"))io.observe(x)})};
watch();

/* The law bars opinion polls on electronic media in the 48 hours before polling closes. Periods come from data/elections/elections.json. */
let periods=[];try{periods=JSON.parse(B.silence||"[]")}catch(e){}
const now=Date.now(), silent=periods.some(([a,b])=>Date.parse(a)<=now&&now<=Date.parse(b));
document.body.classList.toggle("silent",silent);

$$("[data-copy]").forEach(b=>b.addEventListener("click",()=>{const o=b.innerHTML,u=b.parentNode.dataset.u;(navigator.clipboard?navigator.clipboard.writeText(u):Promise.reject()).then(()=>{b.textContent=L("कॉपी हो गया","Copied");setTimeout(()=>{b.innerHTML=o},1800)},()=>{prompt("",u)})}));

/* ---- the readers' vote (poll-worker/) */
const api=silent?"":(B.api||"").replace(/\/$/,"");
const device=()=>{let d=store.get("nw-poll-id");if(!d){d=(crypto.randomUUID?crypto.randomUUID():Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,"0")).join(""));store.set("nw-poll-id",d)}return d};
const vote=$("#vote"), CH=vote?JSON.parse(vote.dataset.names):{};
if(vote&&api){
  const seat=vote.dataset.seat, res=$(".res",vote); let counts=null, err=false;
  const mine=()=>store.get("nw-vote-"+seat);
  const draw=()=>{
    $$("[data-v]",vote).forEach(b=>b.setAttribute("aria-pressed",b.dataset.v===mine()));
    if(err){res.textContent=L("वोट दर्ज नहीं हुआ। थोड़ी देर बाद फिर कोशिश करें।","Your vote was not saved. Please try again in a while.");return}
    const t=counts?Object.values(counts).reduce((a,b)=>a+b,0):0;
    if(!t||!mine()){res.textContent=t?L(`${t} पाठक वोट दे चुके हैं। नतीजा देखने के लिए वोट दें।`,`${t} readers have voted. Vote to see the result.`):"";return}
    const top=Object.keys(CH).reduce((a,b)=>(counts[b]||0)>(counts[a]||0)?b:a), tie=Object.keys(CH).filter(k=>counts[k]===counts[top]).length>1;
    res.innerHTML=`<h3>${tie?L("पाठकों की राय में बराबरी","Readers are split"):L("पाठकों की राय में "+CH[top][0]+" आगे",CH[top][1]+" ahead, say readers")}</h3><ul class="bars caste">${Object.keys(CH).map(k=>{const p=(counts[k]||0)/t*100;return `<li><span class="nm">${L(CH[k][0],CH[k][1])}</span><span class="tr"><i style="width:${p}%;background:${CH[k][2]}"></i></span><b>${p.toFixed(0)}%</b></li>`}).join("")}</ul><p class="fine">${L(`कुल ${t} वोट`,`${t} votes`)}</p>`;watch(res);
  };
  $$("[data-v]",vote).forEach(b=>b.addEventListener("click",async()=>{
    $$("[data-v]",vote).forEach(x=>x.disabled=true);
    try{const r=await fetch(api+"/vote",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({seat,choice:b.dataset.v,device:device()})});if(!r.ok) throw 0;
      counts=(await r.json()).counts;err=false;store.set("nw-vote-"+seat,b.dataset.v)}catch(e){err=true}
    $$("[data-v]",vote).forEach(x=>x.disabled=false);draw()}));
  fetch(api+"/seat?seat="+encodeURIComponent(seat)).then(r=>r.ok?r.json():0).then(j=>{if(j){counts=j.counts;draw()}}).catch(()=>{});
  redraw.push(draw);draw();
}

/* ---- small map on a seat page */
const base="/elections/"+B.state+"/", get=f=>fetch(base+f+"?v="+B.v).then(r=>{if(!r.ok) throw new Error(f);return r.json()});
const mini=$("[data-map]");
if(mini) Promise.all([get("map.json"),get("data.json")]).then(([M,D])=>{
  const no=+mini.dataset.map, me=D.seats.find(s=>s.n===no), P=D.parties, C=Object.fromEntries(D.sides.map(x=>[x[0],x[3]]));
  const f=s=>{const v=!silent&&(s.f||s.s);if(v&&D.proj&&v[1]<=3) return "#c9c6d1";const k=v?v[0]:P[s.a[0]][3];return `color-mix(in srgb,${C[k]||(P[k]||P.OTH)[2]} ${!v?74:v[1]>10?100:v[1]>5?74:v[1]>3?50:28}%,var(--card))`};
  /* keeps the target still on screen while the width shrinks evenly */
  let zoomed=false; const zoomAt=(x,a,b)=>a===b?x:(a-a*(b/a)**x)/(a-b);
  const draw=()=>{
    const near=D.seats.filter(s=>s.d===me.d&&s!==me);
    mini.innerHTML=`<svg viewBox="0 0 ${M.w} ${M.h}" role="img" aria-label="${esc(L(me.h,me.e))}">${D.seats.filter(s=>s.d!==me.d).map(s=>`<path d="${M.p[s.n][0]}"/>`).join("")}<g>${near.map(s=>`<a href="${base+s.u}"><path class="d" style="--f:${f(s)}" d="${M.p[s.n][0]}"><title>${esc(L(s.h,s.e))}</title></path></a>`).join("")}<path class="on" style="--f:${f(me)}" d="${M.p[no][0]}"/></g></svg>`;
    const sv=$("svg",mini), b=$("g",sv).getBBox(), w=Math.max(b.width,b.height*1.25)*1.12, h=w/1.25, to=[b.x+b.width/2-w/2,b.y+b.height/2-h/2,w,h];
    /* open on the whole state, then move in to this district */
    const W=Math.max(M.w,M.h*1.25)*1.04, from=[M.w/2-W/2,M.h/2-W/2.5,W,W/1.25], box=x=>sv.setAttribute("viewBox",from.map((a,i)=>i<2?a+(to[i]-a)*zoomAt(x,from[2],to[2]):a*(to[i]/a)**x).join(" "));
    if(MO&&!zoomed){zoomed=true;sv.classList.add("zoom");box(0);sv.addEventListener("seen",()=>setTimeout(()=>tween(1500,box,()=>sv.classList.remove("zoom")),350));io.observe(sv)}else box(1);
    const put=[];   /* names that would run into one already there are left out; the list below has them */
    [me,...near].forEach(s=>{const t=document.createElementNS("http://www.w3.org/2000/svg","text");t.setAttribute("x",M.p[s.n][1]);t.setAttribute("y",M.p[s.n][2]);t.style.fontSize=w/(s===me?24:32)+"px";t.style.strokeWidth=w/130;t.textContent=L(s.h,s.e);sv.append(t);const q=t.getBBox(),i=q.height*.18;if(put.some(o=>q.x<o.x+o.width&&o.x<q.x+q.width&&q.y+i<o.y+o.height-i&&o.y+i<q.y+q.height-i)) t.remove();else put.push(q)});
  };
  redraw.push(draw);draw();
}).catch(()=>{mini.remove()});

/* ---- the state dashboard */
if($("#bigmap")) Promise.all([get("map.json"),get("data.json")]).then(([M,D])=>{
  const S=D.seats, by={};S.forEach(s=>by[s.n]=s);
  const P=D.parties, GREY="#8a8398", SD=Object.fromEntries(D.sides.map(x=>[x[0],x])), SK=Object.keys(SD), MAIN=D.main, HI2=[MAIN[0],MAIN[1]];
  const col=k=>SD[k]?SD[k][3]:P[k]&&k!=="OTH"?P[k][2]:GREY, nm=k=>SD[k]?L(SD[k][2],SD[k][1]):k==="OTH"||k==="Others"?L("अन्य","Others"):L(P[k][1],P[k][0]);
  const sideOf=p=>P[p][3];
  const sym=(k,c="")=>{const p=SD[k]?SD[k][4]:k, x=P[p]||P.OTH, plain=!x[4];return `<i class="sym${x[4]>1?" pic":""} ${c}" style="--p:${x[2]}" aria-hidden="true">${plain?esc(x[1][0]):`<svg><use href="/elections/symbols.svg#${p.replace(/[^A-Z]/gi,"")}"/></svg>`}</i>`};
  const psym=(k,c="")=>{const x=P[k]||P.OTH;return `<i class="sym${x[4]>1?" pic":""} ${c}" style="--p:${x[2]}" aria-hidden="true">${x[4]?`<svg><use href="/elections/symbols.svg#${k.replace(/[^A-Z]/gi,"")}"/></svg>`:esc(x[1][0])}</i>`};
  const name=s=>L(s.h,s.e), dist=s=>L(D.districts[s.d],s.d), hasV=!silent&&!!S[0].s, hasF=!silent&&!!S[0].f, hasS=hasV||hasF, PJ=hasF?D.proj:null;  /* a survey, a forecast, either; projected seats, where the state shows those instead of a count of leads */
  S.forEach(s=>{s.m=hasF?s.f:s.s});  /* the main reading: our forecast, or the survey where there is none */
  const NOWT=()=>hasF?L("2027 अनुमान","2027 forecast"):L("2027 सर्वे","2027 survey");
  const call=m=>m>10?0:m>5?1:m>3?2:3, CALL=()=>[L("मज़बूत बढ़त (10 से ज़्यादा)","Strong lead (over 10)"),L("साफ़ बढ़त (5 से 10)","Clear lead (5 to 10)"),L("हल्की बढ़त (3 से 5)","Slight lead (3 to 5)"),L("कांटे की टक्कर (3 तक)","Too close (up to 3)")];
  /* where seats are projected, a lead of up to 3 points is given to nobody */
  const even=s=>!!PJ&&s.f[1]<=3, EVEN="#c9c6d1", TOSS=()=>L("कांटे की टक्कर","Too close to call"), eq=`<i class="sym sm" style="--p:${GREY}" aria-hidden="true">=</i>`;
  const TINT=[100,74,50,28], tint=(c,i)=>`color-mix(in srgb,${c} ${TINT[i]}%,var(--card))`;
  const KEY=f=>`<div class="lgd">${CALL().map((t,i)=>`<span><i style="background:${f&&PJ&&i===3?EVEN:`linear-gradient(135deg,${tint(col(HI2[0]),i)} 50%,${tint(col(HI2[1]),i)} 50%)`}"></i>${t}</span>`).join("")}</div>`;
  const count=(f,l=S)=>l.reduce((a,s)=>{const k=f(s);a[k]=(a[k]||0)+1;return a},{});
  const tip=document.createElement("div");tip.id="tip";tip.hidden=true;document.body.append(tip);
  const tipAt=(e,h)=>{tip.innerHTML=h;tip.hidden=false;const w=tip.offsetWidth,t=tip.offsetHeight;tip.style.left=Math.min(innerWidth-w-8,e.clientX+14)+"px";tip.style.top=(e.clientY+t+24>innerHeight?e.clientY-t-12:e.clientY+16)+"px"};
  const stack=(c,keys,total)=>`<div class="stack">${keys.filter(k=>c[k]).map(k=>`<i style="flex:${c[k]};--p:${col(k)}" title="${esc(nm(k))} ${c[k]}">${c[k]/total>.06?c[k]:""}</i>`).join("")}</div>`;
  const legend=(keys)=>`<div class="lgd">${keys.map(k=>`<span><i style="--p:${col(k)}"></i>${esc(nm(k))}</span>`).join("")}</div>`;
  const grp=k=>SD[k]?k:"OTH", ORD=D.order, part=(v,k)=>v[3][SK.indexOf(k)];

  /* map */
  let layer=hasF?"f":hasS?"s":"a", caste=D.caste, sel=null;
  const casteOf=s=>{const x=(s.c||[]).find(c=>c[0]===caste);return x?x[1]:s.c?0:null};
  const casteList=()=>{const t={};S.forEach(s=>(s.c||[]).forEach(([c,v])=>{if(c!=="Other")t[c]=(t[c]||0)+v}));return Object.keys(t).sort((a,b)=>t[b]-t[a]).slice(0,18)};
  const CL=casteList();
  $("#bigmap").innerHTML=`<div id="cap" class="${D.cap||""}" aria-hidden="true"></div><svg viewBox="0 0 ${M.w} ${M.h}" role="img"><g>${S.map(s=>`<path data-n="${s.n}" style="--x:${(M.p[s.n][1]/M.w).toFixed(2)}" d="${M.p[s.n][0]}"/>`).join("")}</g></svg>`;
  const paths={};$$("#bigmap path").forEach(p=>paths[p.dataset.n]=p);
  if(MO){const sv=$("#bigmap svg"),g=sv.firstChild;g.classList.add("enter");sv.addEventListener("seen",()=>setTimeout(()=>g.classList.remove("enter"),1600));io.observe(sv)}
  const fill=s=>{
    if(layer==="f"&&even(s)) return EVEN;
    if(layer==="s"||layer==="f"){const v=s[layer];return tint(col(v[0]),call(v[1]))}
    if(layer==="a") return col(grp(sideOf(s.a[0])));
    if(layer==="b") return col(grp(sideOf(s.b[0])));
    if(layer==="l") return col(s.l);
    const v=casteOf(s), top=Math.max(...S.map(x=>casteOf(x)||0));return v===null?"var(--chip)":`color-mix(in srgb,#1d3c8f ${Math.round(8+92*Math.min(1,v/top))}%,var(--card))`};
  const says=s=>{
    if(layer==="f"&&even(s)) return `${TOSS()}: ${nm(s.f[0])}, ${nm(s.f[2])}`;
    if(layer==="s"||layer==="f"){const v=s[layer];return `${nm(v[0])} ${L("आगे","ahead")}, ${v[1].toFixed(1)} ${L("अंक","pts")}`}
    if(layer==="a") return `${L(P[s.a[0]][1],P[s.a[0]][0])} ${L("जीती","won")}`;
    if(layer==="b") return `${L(P[s.b[0]][1],P[s.b[0]][0])} ${L("जीती","won")}`;
    if(layer==="l") return `${nm(s.l)} ${L("आगे","ahead")}`;
    const v=casteOf(s);return v===null?L("जांच चल रही है","being checked"):`${L(D.castes[caste],caste)} ${v?v.toFixed(1)+"%":L("0.1% से कम या सूची में नहीं","not listed")}`};
  function info(s){
    const el=$("#info"); sel=s; Object.values(paths).forEach(p=>p.classList.remove("on"));
    if(!s){el.innerHTML=`<h3>${L("कोई सीट चुनें","Pick a seat")}</h3><p>${L("नक़्शे पर दबाएं या नाम से खोजें।","Tap the map or search by name.")}</p>`;return}
    paths[s.n].classList.add("on");paths[s.n].parentNode.append(paths[s.n]);
    el.innerHTML=`<h3>${esc(name(s))}</h3><p class="fine">${esc(dist(s))}</p>
    ${hasS?`${hasF?`<p class="kick">${NOWT()}</p>`:""}<p class="win">${even(s)?`${eq}<span>${TOSS()} <em>${esc(nm(s.m[0]))}, ${esc(nm(s.m[2]))}</em></span>`:`${sym(s.m[0])}<span>${esc(nm(s.m[0]))} ${L("आगे","ahead")} <em>${s.m[1].toFixed(1)} ${L("अंक","pts")}</em></span>`}</p>${stack({...Object.fromEntries(SK.map((k,i)=>[k,s.m[3][i]])),OTH:Math.max(0,+(100-s.m[3].reduce((a,b)=>a+b)).toFixed(1))},[...SK,"OTH"],100).replace(/>(\d+\.\d+)</g,(m,x)=>`>${Math.round(x)}%<`)}${hasF&&hasV?`<p>${L("सर्वे","Survey")}: <b>${esc(nm(s.s[0]))}</b> <em>${s.s[1].toFixed(1)} ${L("अंक आगे","pts ahead")}</em></p>`:""}`:""}
    <p>2022: <b>${esc(L(P[s.a[0]][1],P[s.a[0]][0]))}</b> <em>${esc(s.a[2])}</em></p><p>2017: <b>${esc(L(P[s.b[0]][1],P[s.b[0]][0]))}</b> <em>${esc(s.b[1])}</em></p>
    <a class="btn" href="${base+s.u}">${L("पूरा हाल देखें","See full details")} →</a>`;watch(el);
  }
  /* the year and its tally beside the map; the numbers run from the last layer to this one */
  let shown={}, run=0;
  function caption(){
    const el=$("#cap"), k={f:s=>s.f[0],s:s=>s.s[0],a:s=>sideOf(s.a[0]),b:s=>sideOf(s.b[0]),l:s=>s.l}[layer];el.hidden=!k;if(!k) return;
    const c=layer==="f"&&PJ?PJ.expect:count(k), list=[...MAIN,...ORD.filter(x=>!MAIN.includes(x)&&x!=="OTH"&&(c[x]||0)>=(S.length>100?10:1)),...(S.length<=100&&c.OTH?["OTH"]:[])], from=shown, me=++run;shown=c;
    el.innerHTML=`<b>${{f:NOWT(),s:L("2027 सर्वे","2027 survey"),a:"2022",b:"2017",l:"2024"}[layer]}</b>${list.map(x=>`<span><i style="--p:${col(x)}"></i>${esc(nm(x))} <u style="text-decoration:none">${c[x]||0}</u></span>`).join("")}`;
    if(MO&&from!==c) $$("u",el).forEach((u,i)=>{const x=list[i],a=from[x]||0,b=c[x]||0;tween(700,t=>{if(me===run)u.textContent=Math.round(a+(b-a)*t)})});
  }
  const YEARS=["b","a","l",...(hasF?["f"]:hasS?["s"]:[])];let timer=0;
  const stop=()=>{clearInterval(timer);timer=0};
  function play(){
    if(timer){stop();paint();return}
    let i=0;layer=YEARS[0];timer=1;paint();timer=setInterval(()=>{layer=YEARS[++i];if(i===YEARS.length-1)stop();paint()},2000);
  }
  function paint(){
    const ls=[...(hasF?[["f",NOWT()]]:[]),...(hasV?[["s",L("2027 सर्वे","2027 survey")]]:[]),["l",L("2024 लोकसभा","2024 Lok Sabha")],["a","2022"],["b","2017"],...(CL.length?[["c",L("जाति","Caste")]]:[])];
    const held=document.activeElement?.matches?.("[data-play]");
    $("#layers").innerHTML=ls.map(([k,t])=>`<button type="button" data-k="${k}" aria-pressed="${k===layer}">${t}</button>`).join("")+`<button type="button" class="play" data-play>${timer?`<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M2 1h3.5v12H2zM8.5 1H12v12H8.5z"/></svg>${L("रोकें","Pause")}`:`<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M2 .5 13 7 2 13.5z"/></svg>${L("2017 से अब तक","2017 to now")}`}</button>`+(layer==="c"?`<select id="castes" aria-label="${L("जाति चुनें","Choose a community")}">${CL.map(c=>`<option value="${esc(c)}"${c===caste?" selected":""}>${esc(L(D.castes[c],c))}</option>`).join("")}</select>`:"");if(held)$("[data-play]").focus({preventScroll:true});
    S.forEach(s=>paths[s.n].style.setProperty("--f",fill(s)));caption();
    const lg=$("#legend");
    if(layer==="s"||layer==="f") lg.innerHTML=legend([...new Set(S.filter(s=>layer!=="f"||!even(s)).map(s=>s[layer][0]))].sort((a,b)=>ORD.indexOf(grp(a))-ORD.indexOf(grp(b))))+KEY(layer==="f")+(layer==="f"&&PJ?`<p class="fine">${L("रंग बताता है कि सीट पर आज बढ़त किसकी है। हर बढ़त जीत में नहीं बदलती, इसलिए नक़्शे की गिनती ऊपर की अनुमानित सीटों के बराबर नहीं होगी।","The colour shows who is ahead in the seat today. Not every lead turns into a win, so a count of the map will not equal the projected seats above.")}</p>`:"");
    else if(layer==="c"){const top=Math.max(...S.map(x=>casteOf(x)||0));lg.innerHTML=`<div class="lgd"><span>0%<i class="grad" style="--g0:color-mix(in srgb,#1d3c8f 8%,var(--card));--g1:#1d3c8f"></i>${top.toFixed(0)}%</span></div><p class="fine">${L("अस्थायी प्रतिशत, फ़ीडबैक पर आधारित। असली मतदाताओं की तस्वीर अलग हो सकती है।","Tentative percentages based on feedback. The actual electorate may differ.")}</p>`}
    else lg.innerHTML=legend([...SK,"OTH"])+(D.note[layer]?`<p class="fine">${L(D.note[layer][0],D.note[layer][1])}</p>`:"");
  }
  $("#layers").addEventListener("click",e=>{if(e.target.closest("[data-play]")){play();$("[data-play]").focus({preventScroll:true});return}const b=e.target.closest("[data-k]");if(b){stop();layer=b.dataset.k;paint();$(`[data-k="${layer}"]`).focus({preventScroll:true})}});
  $("#layers").addEventListener("change",e=>{if(e.target.id==="castes"){caste=e.target.value;paint();$("#castes").focus()}});
  const bm=$("#bigmap");
  bm.addEventListener("pointermove",e=>{const p=e.target.closest("path");if(!p||e.pointerType==="touch"){tip.hidden=true;return}const s=by[p.dataset.n];tipAt(e,`<b>${esc(name(s))}</b><br>${esc(says(s))}`)});
  bm.addEventListener("pointerleave",()=>{tip.hidden=true});
  bm.addEventListener("click",e=>{const p=e.target.closest("path");if(p) info(by[p.dataset.n])});
  const find=$("#find");
  find.addEventListener("input",()=>{const q=find.value.trim().toLowerCase();const s=S.find(s=>(s.e+", "+s.d).toLowerCase()===q||(s.h+", "+D.districts[s.d])===find.value.trim())||(q.length>2&&S.filter(s=>s.e.toLowerCase().startsWith(q)||s.h.startsWith(find.value.trim())).length===1&&S.find(s=>s.e.toLowerCase().startsWith(q)||s.h.startsWith(find.value.trim())));if(s) info(s)});

  /* one dot per seat, strongest leads at the two ends */
  function hemi(){
    const el=$("#hemi");if(!el||!hasS) return;
    const n=S.length, [rows,r0,gap,dot]=n>200?[11,150,19,7.4]:n>100?[7,166,29,11.5]:n>50?[5,170,40,15]:[4,180,47,18], R=[...Array(rows)].map((_,i)=>r0+i*gap), sum=R.reduce((a,b)=>a+b);
    let per=R.map(r=>Math.floor(r/sum*n)), left=n-per.reduce((a,b)=>a+b);for(let i=rows-1;left>0;i=(i-1+rows)%rows,left--)per[i]++;
    const pts=[];R.forEach((r,i)=>{for(let j=0;j<per[i];j++){const a=Math.PI*(1-j/(per[i]-1));pts.push([a,360+r*Math.cos(a),350-r*Math.sin(a)])}});
    pts.sort((a,b)=>b[0]-a[0]||a[1]-b[1]);
    const seq=S.slice().sort((a,b)=>{const g=ORD.indexOf(grp(a.m[0]))-ORD.indexOf(grp(b.m[0]));return g||(grp(a.m[0])===ORD.at(-1)?a.m[1]-b.m[1]:b.m[1]-a.m[1])});
    const maj=Math.floor(D.total/2)+1;
    const flat=PJ?ORD.flatMap(k=>Array(PJ.expect[k]||0).fill(k)):null, tot=PJ?PJ.expect:count(s=>grp(s.m[0]));
    el.innerHTML=`<svg viewBox="0 0 720 372" role="img" aria-label="${esc(ORD.map(k=>nm(k)+" "+(tot[k]||0)).join(", "))}">${flat?flat.map((k,i)=>`<circle cx="${pts[i][1].toFixed(1)}" cy="${pts[i][2].toFixed(1)}" r="${dot}" style="--i:${(i/n).toFixed(3)};fill:${col(k)}"/>`).join(""):seq.map((s,i)=>`<circle cx="${pts[i][1].toFixed(1)}" cy="${pts[i][2].toFixed(1)}" r="${dot}" data-n="${s.n}" style="--i:${(i/n).toFixed(3)};fill:${tint(col(s.m[0]),call(s.m[1]))};cursor:pointer"/>`).join("")}<text x="360" y="312" text-anchor="middle" style="font:800 44px Poppins,sans-serif;fill:var(--ink)">${maj}</text><text x="360" y="340" text-anchor="middle" style="font:600 18px Mukta,sans-serif;fill:var(--mute)">${L("बहुमत के लिए","for a majority")}</text></svg>`;
  }
  const hm=$("#hemi");
  if(hm){hm.addEventListener("pointermove",e=>{const c=e.target.closest("circle[data-n]");if(!c){tip.hidden=true;return}const s=by[c.dataset.n];tipAt(e,`<b>${esc(name(s))}</b><br>${esc(nm(s.m[0]))} +${s.m[1].toFixed(1)}`)});hm.addEventListener("pointerleave",()=>{tip.hidden=true});hm.addEventListener("click",e=>{const c=e.target.closest("circle[data-n]");if(c)location.href=base+by[c.dataset.n].u})}

  function charts(){
    const n=S.length, c17=count(s=>grp(sideOf(s.b[0]))), c22=count(s=>grp(sideOf(s.a[0]))), c24=count(s=>grp(s.l));
    const r=(y,c)=>`<div class="rowbar"><b>${y}</b>${stack(c,ORD,n)}</div>`;
    $("#swing").innerHTML=`<h2>${L("तीन चुनाव"+(hasF?" और हमारा अनुमान":hasS?" और आज का सर्वे":""),hasF?"Three elections and our forecast":hasS?"Three elections and today's survey":"Three elections")}</h2>${r("2017",c17)}${r("2022",c22)}${r(L("2024 लोकसभा","2024 Lok Sabha"),c24)}${hasS?r(NOWT(),PJ?PJ.expect:count(s=>grp(s.m[0]))):""}${legend(ORD)}<p class="fine">${hasS?L("कितनी सीटों पर कौन जीता या आगे रहा, आज के गठबंधन के हिसाब से।","Seats won or led, by today's alliances."):L("कितनी सीटों पर कौन जीता या आगे रहा।","Seats won or led.")}${PJ?" "+L("2027 में अनुमानित सीटें हैं।","For 2027, projected seats."):""}</p>`;
    if(!hasS) return;
    /* who moves where: 2022 on the left, survey on the right */
    const KS=[...MAIN,"X"], wide=MAIN.length>2, g3=k=>MAIN.includes(k)?k:"X", W=wide?680:560,X0=wide?160:Math.max(100,...MAIN.map(k=>nm(k).length*8.6+26)),x1=X0+12,x2=W-x1,H=300,pad=wide?28:14,u=(H-(KS.length-1)*pad)/n, m={};
    if(PJ) KS.forEach(a=>KS.forEach(b=>{const v=PJ.moves[a][b];if(v)m[a+">"+b]=v}));
    else S.forEach(s=>{const k=g3(sideOf(s.a[0]))+">"+g3(s.m[0]);m[k]=(m[k]||0)+1});
    const tl={},tr={};KS.forEach(a=>KS.forEach(b=>{const v=m[a+">"+b]||0;tl[a]=(tl[a]||0)+v;tr[b]=(tr[b]||0)+v}));
    const pos=t=>{let y=0;const o={};KS.forEach(k=>{o[k]=y;y+=t[k]*u+pad});return o}, yl=pos(tl),yr=pos(tr),ol={...yl},or={...yr}, c3=k=>k==="X"?GREY:col(k), n3=k=>k==="X"?L("अन्य","Others"):nm(k);
    let f="";KS.forEach(a=>KS.forEach(b=>{const v=m[a+">"+b];if(!v) return;const h=v*u,y1=ol[a],y2=or[b];ol[a]+=h;or[b]+=h;f+=`<path d="M${x1} ${y1}C${W/2} ${y1} ${W/2} ${y2} ${x2} ${y2}V${y2+h}C${W/2} ${y2+h} ${W/2} ${y1+h} ${x1} ${y1+h}Z" fill="${c3(a)}" opacity="${a===b?.28:.7}"><title>${n3(a)} → ${n3(b)}: ${v}</title></path>`}));
    const node=(x,y,t,anchor,tx)=>KS.map(k=>`<rect x="${x}" y="${y[k]}" width="12" height="${Math.max(2,t[k]*u)}" rx="3" fill="${c3(k)}"/><text x="${tx}" y="${y[k]+Math.max(8,t[k]*u/2)+5}" text-anchor="${anchor}">${n3(k)} ${t[k]}</text>`).join("");
    const lost=(a,b)=>m[a+">"+b]||0;
    const A=MAIN.reduce((a,b)=>tl[b]>tl[a]?b:a), kept=lost(A,A), [M1,M2]=MAIN, a1=n3(A);
    const say=PJ?L(`2022 में ${a1} ने <b>${tl[A]}</b> सीटें जीती थीं। अनुमान है कि इनमें से क़रीब <b>${kept}</b> वह फिर जीतेगी और <b>${tl[A]-kept}</b> किसी और के पास जाएंगी।`,`${a1} won <b>${tl[A]}</b> seats in 2022. We project that it keeps about <b>${kept}</b> of them and loses <b>${tl[A]-kept}</b>.`):wide?L(`2022 में ${a1} ने <b>${tl[A]}</b> सीटें जीती थीं। इनमें से <b>${kept}</b> पर वह अब भी आगे है और <b>${tl[A]-kept}</b> पर कोई और।`,`${a1} won <b>${tl[A]}</b> seats in 2022. It is still ahead in <b>${kept}</b> of them; someone else leads in <b>${tl[A]-kept}</b>.`)
      :L(`${M1} की जीती <b>${lost(M1,M2)}</b> सीटों पर अब ${M2} आगे है। ${M2} की <b>${lost(M2,M1)}</b> सीटों पर ${M1} आगे है।`,`${M2} now leads in <b>${lost(M1,M2)}</b> seats that ${M1} won. ${M1} leads in <b>${lost(M2,M1)}</b> that ${M2} won.`);
    $("#flow").innerHTML=`<h2>${L("2022 के बाद कौन-सी सीटें पलटीं","Seats that have moved since 2022")}</h2><svg class="${wide?"wide":""}" viewBox="0 0 ${W} ${H+30}" role="img"><g class="flows">${f}</g>${node(X0,yl,tl,"end",X0-8)}${node(x2,yr,tr,"start",x2+20)}</svg>
    <p>${say}</p>`;
    $("#regions").innerHTML=`<h2>${PJ?L("किस इलाक़े में कितनी सीटें","Projected seats by region"):L("किस इलाक़े में कौन आगे","Who leads in each region")}</h2>`+Object.entries(D.regions).map(([k,v])=>{const l=S.filter(s=>s.r===k),q=l.reduce((a,s)=>a+s.q,0),sh=k=>(l.reduce((a,s)=>a+part(s.m,k)*s.q,0)/q).toFixed(0);return `<div class="rowbar"><b>${esc(L(v[1],v[0]))}</b>${stack(PJ?PJ.regions[k]:count(s=>grp(s.m[0]),l),ORD,l.length)}<small>${l.length} ${L("सीटें","seats")} · ${L("वोट","votes")}: ${MAIN.map(k=>esc(nm(k))+" "+sh(k)+"%").join(", ")}</small></div>`}).join("")+legend(ORD);
    const PALE=k=>["#ee7d11","#e2700a","#23a08a"].includes(col(k));
    const cs=k=>[0,1,2,...(PJ?[]:[3])].map(i=>S.filter(s=>s.m[0]===k&&call(s.m[1])===i).length);
    const bar=k=>{const v=cs(k),t=v.reduce((a,b)=>a+b);return PJ&&!t?"":`<div class="rowbar"><b>${esc(nm(k))}${PJ?"":` <em>${t}</em>`}</b><div class="stack">${v.map((x,i)=>`<i style="flex:${x};--p:${tint(col(k),i)};color:${i>1||PALE(k)?"var(--ink)":"#fff"}" title="${esc(CALL()[i])}: ${x}">${x||""}</i>`).join("")}</div></div>`};
    const close=S.slice().sort((a,b)=>a.m[1]-b.m[1]).slice(0,6), li=s=>`<li>${PJ?eq:sym(s.m[0],"sm")}<a class="nm" href="${base+s.u}">${esc(name(s))}</a><b>${s.m[1].toFixed(1)}</b></li>`;
    $("#strength").innerHTML=`<h2>${L("बढ़त कितनी पक्की है","How firm is the lead")}</h2>${MAIN.map(bar).join("")}${PJ?`<div class="rowbar"><b>${TOSS()}</b><div class="stack"><i style="flex:1;--p:${EVEN};color:var(--ink)">${S.filter(even).length}</i></div></div>`:""}${KEY(true)}${PJ?`<p class="fine">${L("यह आज की बढ़त है, अनुमानित सीटें नहीं।","These are today's leads, not projected seats.")}</p>`:""}<h3>${L("सबसे कड़ी टक्कर (अंकों का फ़र्क़)","Closest seats (gap in points)")}</h3><ul class="bars">${close.map(li).join("")}</ul>`;
  }

  /* table */
  let key=hasS?"m":"n", dir=1, show=25; const F={d:"",r:"",w:"",x:""};
  const flip=s=>hasS&&!even(s)&&grp(sideOf(s.a[0]))!==grp(s.m[0]);
  function table(){
    const l=S.filter(s=>(!F.d||s.d===F.d)&&(!F.r||s.r===F.r)&&(!F.x||s.x===F.x)&&(!F.w||(F.w==="flip"?flip(s):F.w==="close"?s.m[1]<=3:!even(s)&&grp(s.m[0])===F.w)));
    const val=key[0]==="v"?s=>-part(s.m,key.slice(1)):{n:s=>s.n,h:s=>name(s),d:s=>dist(s),m:s=>s.m[1],w:s=>even(s)?"~":s.m[0],a:s=>s.a[0]}[key];
    l.sort((a,b)=>{const x=val(a),y=val(b);return dir*(typeof x==="string"?x.localeCompare(y,L("hi","en")):x-y)||a.n-b.n});
    const th=(k,t,c="")=>`<th class="${c}" aria-sort="${key===k?(dir>0?"ascending":"descending"):"none"}"><button type="button" data-s="${k}">${t}${key===k?(dir>0?" ↑":" ↓"):""}</button></th>`;
    const opt=(v,t,cur)=>`<option value="${esc(v)}"${v===cur?" selected":""}>${esc(t)}</option>`;
    $("#table").innerHTML=`<h2>${L("सभी सीटें","All seats")} <em>${l.length}</em></h2><div class="filters">
    <select data-f="r" aria-label="${L("इलाक़ा","Region")}">${opt("",L("सभी इलाक़े","All regions"),F.r)}${Object.entries(D.regions).map(([k,v])=>opt(k,L(v[1],v[0]),F.r)).join("")}</select>
    <select data-f="d" aria-label="${L("ज़िला","District")}">${opt("",L("सभी ज़िले","All districts"),F.d)}${[...new Set(S.filter(s=>!F.r||s.r===F.r).map(s=>s.d))].sort((a,b)=>L(D.districts[a],a).localeCompare(L(D.districts[b],b),L("hi","en"))).map(d=>opt(d,L(D.districts[d],d),F.d)).join("")}</select>
    ${hasS?`<select data-f="w" aria-label="${L("कौन आगे","Who leads")}">${opt("",L("सब","All results"),F.w)}${MAIN.map(k=>opt(k,L(nm(k)+" आगे",nm(k)+" ahead"),F.w)).join("")}${opt("close",L("कांटे की टक्कर","Too close to call"),F.w)}${opt("flip",L("2022 से पलटी सीटें","Changed since 2022"),F.w)}</select>`:""}
    <select data-f="x" aria-label="${L("आरक्षण","Reservation")}">${opt("",L("सामान्य और आरक्षित","General and reserved"),F.x)}${opt("SC",L("SC आरक्षित","SC reserved"),F.x)}${S.some(s=>s.x==="ST")?opt("ST",L("ST आरक्षित","ST reserved"),F.x):""}</select></div>
    <div class="tw"><table><thead><tr>${th("h",L("सीट","Seat"))}${th("d",L("ज़िला","District"),"opt")}${th("a","2022","opt")}${hasS?th("w",L("अब आगे","Ahead now"))+th("m",L("फ़र्क़","Gap"),"r")+MAIN.map(k=>th("v"+k,esc(nm(k))+" %","r opt")).join(""):""}</tr></thead><tbody>${l.slice(0,show).map(s=>`<tr><td><a href="${base+s.u}">${esc(name(s))}</a></td><td class="opt">${esc(dist(s))}</td><td class="opt">${psym(s.a[0],"sm")}${esc(L(P[s.a[0]][1],P[s.a[0]][0]))}</td>${hasS?`<td>${even(s)?eq+TOSS():sym(s.m[0],"sm")+esc(nm(s.m[0]))}</td><td class="r">${s.m[1].toFixed(1)}</td>${MAIN.map(k=>`<td class="r opt">${part(s.m,k).toFixed(1)}</td>`).join("")}`:""}</tr>`).join("")}</tbody></table></div>${l.length>show?`<button type="button" class="btn alt more" data-more>${L("और सीटें देखें","Show more seats")}</button>`:""}`;
  }
  const T=$("#table");
  T.addEventListener("click",e=>{const b=e.target.closest("[data-s]");if(b){if(key===b.dataset.s)dir=-dir;else{key=b.dataset.s;dir=1}table();$(`[data-s="${key}"]`,T).focus();return}if(e.target.closest("[data-more]")){show+=75;table()}});
  T.addEventListener("change",e=>{const f=e.target.dataset.f;if(!f) return;F[f]=e.target.value;if(f==="r")F.d="";show=25;table();$(`[data-f="${f}"]`,T).focus()});

  /* what readers think, added up */
  let RD=null;
  function readers(){
    const el=$("#readers");if(!RD) return;
    const lead={};let votes=0;Object.values(RD).forEach(c=>{const t=Object.values(c).reduce((a,b)=>a+b,0);votes+=t;const m=Math.max(...Object.values(c)),w=Object.keys(c).filter(k=>c[k]===m);if(t&&w.length===1)lead[w[0]]=(lead[w[0]]||0)+1});
    const tot=Object.values(lead).reduce((a,b)=>a+b,0);if(!tot) return;
    el.hidden=false;el.innerHTML=`<h2>${L("पाठकों की राय में कौन आगे","Who readers think is ahead")}</h2>${stack(lead,ORD,tot)}${legend(ORD)}<p class="fine">${L(`${tot} सीटों पर पाठकों की राय, कुल ${votes} वोट। यह सर्वे नहीं है।`,`Readers' view in ${tot} seats, ${votes} votes in all. This is not a survey.`)}</p>`;
  }
  if(api) fetch(api+"/state?state="+B.state).then(r=>r.ok?r.json():0).then(j=>{if(j){RD=j.seats;readers()}}).catch(()=>{});

  const all=()=>{find.placeholder=L("सीट का नाम लिखें","Type a seat's name");find.setAttribute("aria-label",find.placeholder);$("#seatlist").innerHTML=S.map(s=>`<option value="${esc(L(s.h+", "+D.districts[s.d],s.e+", "+s.d))}">`).join("");paint();info(sel);hemi();charts();table();readers();watch()};
  redraw.push(all);lang(en()?"en":"hi");
}).catch(e=>{console.error(e);$("#bigmap").textContent=L("नक़्शा नहीं खुला। पेज फिर से खोलें।","The map did not load. Please reload the page.")});
lang(en()?"en":"hi");
})();

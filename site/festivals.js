/* Festivals and special days, and the greeting poster maker at /festivals/. Loaded by site/index.html.
   Each day: [Hindi name, English name, symbol, Hindi greeting, English greeting, 1 if it is a day of mourning or tribute].
   Festivals that follow the Moon are listed by full date in MOVING, for one year at a time: ADD THE NEXT YEAR'S DATES EACH
   DECEMBER, checked against a panchang and the government holiday list. Where calendars differ, both days are listed. */
window.NWFest=(function(){
const FIXED={
"01-01":["नया साल","New Year","🎉","नए साल की ढेरों शुभकामनाएं!","Wishing you a very happy new year!"],
"01-03":["सावित्रीबाई फुले जयंती","Savitribai Phule Jayanti","📖","देश की पहली महिला शिक्षिका को नमन।","Honouring a pioneer of girls' education.",1],
"01-12":["राष्ट्रीय युवा दिवस","National Youth Day","💪","उठो, जागो और लक्ष्य पाने तक मत रुको।","Arise, awake, and stop not till the goal is reached."],
"01-23":["पराक्रम दिवस","Parakram Diwas","🇮🇳","नेताजी सुभाष चंद्र बोस को नमन।","Remembering Netaji Subhas Chandra Bose.",1],
"01-24":["राष्ट्रीय बालिका दिवस","National Girl Child Day","👧","हर बेटी को पढ़ने और आगे बढ़ने का हक़ है।","Every girl deserves to learn and to lead."],
"01-25":["राष्ट्रीय मतदाता दिवस","National Voters' Day","🗳️","मेरा वोट, मेरी ताक़त।","My vote, my voice."],
"01-26":["गणतंत्र दिवस","Republic Day","🇮🇳","गणतंत्र दिवस की शुभकामनाएं। जय हिंद!","Happy Republic Day. Jai Hind!"],
"01-30":["शहीद दिवस","Martyrs' Day","🕊️","बापू को शत-शत नमन।","In memory of Mahatma Gandhi.",1],
"02-19":["शिवाजी जयंती","Shivaji Jayanti","🚩","छत्रपति शिवाजी महाराज को नमन।","Saluting Chhatrapati Shivaji Maharaj."],
"02-21":["मातृभाषा दिवस","Mother Language Day","🗣️","अपनी भाषा, अपना गर्व।","My language, my pride."],
"02-28":["राष्ट्रीय विज्ञान दिवस","National Science Day","🔬","सवाल पूछते रहिए, सीखते रहिए।","Keep asking, keep learning."],
"03-08":["महिला दिवस","Women's Day","🌸","हर महिला को सम्मान और शुभकामनाएं।","Respect and best wishes to every woman."],
"03-22":["विश्व जल दिवस","World Water Day","💧","जल है तो कल है।","Save water, save tomorrow."],
"03-23":["शहीद दिवस","Shaheed Diwas","🇮🇳","भगत सिंह, राजगुरु और सुखदेव को नमन।","Remembering Bhagat Singh, Rajguru and Sukhdev.",1],
"04-07":["विश्व स्वास्थ्य दिवस","World Health Day","🩺","सेहत ही असली दौलत है।","Health is the real wealth."],
"04-14":["आंबेडकर जयंती","Ambedkar Jayanti","📘","बाबासाहेब को शत-शत नमन।","Honouring Babasaheb Ambedkar."],
"04-22":["पृथ्वी दिवस","Earth Day","🌍","धरती हमारी है, इसे बचाना भी हमें है।","One earth. Let us look after it."],
"05-01":["मज़दूर दिवस","Labour Day","🛠️","मेहनत करने वाले हर हाथ को सलाम।","Saluting every working hand."],
"06-05":["पर्यावरण दिवस","Environment Day","🌳","आज एक पेड़ ज़रूर लगाएं।","Plant a tree today."],
"06-21":["योग दिवस","Yoga Day","🧘","करें योग, रहें निरोग।","Practise yoga, stay well."],
"07-01":["डॉक्टर्स दिवस","Doctors' Day","🩺","हर डॉक्टर को दिल से धन्यवाद।","Thank you to every doctor."],
"08-15":["स्वतंत्रता दिवस","Independence Day","🇮🇳","आज़ादी का दिन मुबारक। जय हिंद!","Happy Independence Day. Jai Hind!"],
"08-29":["राष्ट्रीय खेल दिवस","National Sports Day","🏑","मेजर ध्यानचंद को नमन।","Remembering Major Dhyan Chand."],
"09-05":["शिक्षक दिवस","Teachers' Day","🍎","सभी गुरुजनों को प्रणाम।","Gratitude to all our teachers."],
"09-14":["हिन्दी दिवस","Hindi Diwas","✍️","हिन्दी दिवस की शुभकामनाएं।","Happy Hindi Diwas."],
"10-02":["गांधी जयंती","Gandhi Jayanti","🕊️","सत्य और अहिंसा के रास्ते को नमन।","Honouring the path of truth and non-violence.",1],
"10-31":["राष्ट्रीय एकता दिवस","National Unity Day","🤝","सरदार पटेल को नमन।","Remembering Sardar Patel."],
"11-14":["बाल दिवस","Children's Day","🎈","सभी बच्चों को ढेर सारा प्यार।","Lots of love to every child."],
"11-26":["संविधान दिवस","Constitution Day","📜","हम, भारत के लोग।","We, the people of India."],
"12-04":["नौसेना दिवस","Navy Day","⚓","समंदर के रखवालों को सलाम।","Saluting the guardians of our seas."],
"12-07":["सशस्त्र सेना झंडा दिवस","Armed Forces Flag Day","🎖️","देश के जवानों को सलाम।","Saluting our armed forces."],
"12-16":["विजय दिवस","Vijay Diwas","🎖️","1971 के वीरों को नमन।","Remembering the heroes of 1971.",1],
"12-23":["किसान दिवस","Kisan Diwas","🌾","अन्नदाता को सलाम। किसान दिवस की शुभकामनाएं।","Saluting the farmers who feed us."],
"12-25":["क्रिसमस","Christmas","🎄","क्रिसमस की ढेरों शुभकामनाएं!","Merry Christmas!"],
"12-31":["साल की आख़िरी शाम","New Year's Eve","🎆","जाते साल को धन्यवाद, नए साल का स्वागत।","Goodbye to the old year, welcome to the new."]};
const LOHRI=["लोहड़ी","Lohri","🔥","लोहड़ी की लख-लख बधाइयां!","Happy Lohri!"], SANK=["मकर संक्रांति और पोंगल","Makar Sankranti and Pongal","🪁","तिल-गुड़ खाइए, मीठा-मीठा बोलिए।","Wishing you a sweet and bright harvest season!"],
 HOLI=["होली","Holi","🎨","रंगों भरी होली की शुभकामनाएं!","Have a bright and colourful Holi!"];
const MOVING={
"2027-01-13":LOHRI,"2027-01-14":LOHRI,"2027-01-15":SANK,
"2027-02-11":["वसंत पंचमी","Vasant Panchami","🌼","मां सरस्वती ज्ञान और विद्या दें।","May the season bring wisdom and joy."],
"2027-03-06":["महाशिवरात्रि","Maha Shivratri","🔱","हर हर महादेव!","Har Har Mahadev!"],
"2027-03-10":["ईद-उल-फ़ित्र","Eid-ul-Fitr","🌙","ईद मुबारक! सबके घर ख़ुशियां आएं।","Eid Mubarak to you and your family!"],
"2027-03-21":["होलिका दहन","Holika Dahan","🔥","बुराई पर अच्छाई की जीत हो।","May good always win over evil."],
"2027-03-22":HOLI,"2027-03-23":HOLI,
"2027-04-07":["नवरात्रि और गुड़ी पड़वा","Navratri, Ugadi and Gudi Padwa","🪔","नया संवत्सर आपके लिए शुभ हो।","Wishing you a happy new beginning."],
"2027-04-15":["राम नवमी","Ram Navami","🏹","राम नवमी की शुभकामनाएं। जय श्री राम!","Happy Ram Navami!"],
"2027-04-20":["हनुमान जयंती","Hanuman Jayanti","🚩","जय बजरंगबली! सबके संकट दूर हों।","Happy Hanuman Jayanti!"],
"2027-05-09":["अक्षय तृतीया","Akshaya Tritiya","🪙","आपके घर सुख और समृद्धि बनी रहे।","May joy and prosperity stay with you."],
"2027-05-17":["ईद-उल-अज़हा","Eid-ul-Adha","🌙","बक़रीद मुबारक!","Eid Mubarak!"],
"2027-05-20":["बुद्ध पूर्णिमा","Buddha Purnima","🪷","सबके मन में शांति रहे।","May peace be with everyone."],
"2027-07-05":["रथ यात्रा","Rath Yatra","🛕","जय जगन्नाथ!","Jai Jagannath!"],
"2027-07-18":["गुरु पूर्णिमा","Guru Purnima","🙏","सभी गुरुजनों को प्रणाम।","Gratitude to all our teachers."],
"2027-08-17":["रक्षाबंधन","Raksha Bandhan","🧵","भाई-बहन का प्यार सदा बना रहे।","Celebrating the bond of brothers and sisters."],
"2027-08-25":["जन्माष्टमी","Janmashtami","🦚","नंद के आनंद भयो, जय कन्हैया लाल की!","Happy Janmashtami!"],
"2027-09-04":["गणेश चतुर्थी","Ganesh Chaturthi","🐘","गणपति बप्पा मोरया!","Ganpati Bappa Morya!"],
"2027-09-12":["ओणम","Onam","🌼","ओणम की शुभकामनाएं!","Happy Onam!"],
"2027-09-30":["शारदीय नवरात्रि","Sharad Navratri","🪔","नवरात्रि की शुभकामनाएं। जय माता दी!","Happy Navratri!"],
"2027-10-09":["दशहरा","Dussehra","🏹","विजयादशमी की शुभकामनाएं।","Happy Dussehra!"],
"2027-10-18":["करवा चौथ","Karwa Chauth","🌕","करवा चौथ की शुभकामनाएं।","Happy Karwa Chauth!"],
"2027-10-27":["धनतेरस","Dhanteras","🪙","आपके घर सुख और समृद्धि आए।","Wishing you health and prosperity."],
"2027-10-29":["दीपावली","Diwali","🪔","दीये आपके घर ख़ुशियां लाएं। शुभ दीपावली!","May your home shine with joy. Happy Diwali!"],
"2027-10-30":["गोवर्धन पूजा","Govardhan Puja","🐄","गोवर्धन पूजा की शुभकामनाएं।","Happy Govardhan Puja!"],
"2027-10-31":["भाई दूज","Bhai Dooj","🌸","भाई-बहन का साथ सदा बना रहे।","Happy Bhai Dooj!"],
"2027-11-04":["छठ पूजा","Chhath Puja","🌅","छठी मैया सबका भला करें।","Happy Chhath Puja!"],
"2027-11-14":["गुरु नानक जयंती","Guru Nanak Jayanti","🙏","गुरुपर्व की लख-लख बधाइयां।","Happy Gurpurab!"]};
/* For any day of the year */
const ANY=[["सुप्रभात","Good morning","🌅","आपका दिन अच्छा और शुभ हो।","Have a lovely day ahead."],
["जन्मदिन मुबारक","Happy birthday","🎂","जन्मदिन की ढेरों शुभकामनाएं! ख़ुश रहिए।","Many happy returns of the day!"],
["शादी की सालगिरह","Happy anniversary","💐","आप दोनों का साथ सदा बना रहे।","Wishing you both a lifetime of joy."],
["बधाई हो","Congratulations","🏆","इस कामयाबी के लिए दिल से बधाई!","Well done on this success!"]];
const S={
hi:{t:"त्योहार और पोस्टर",sub:"दिन चुनिए, अपना नाम लिखिए और शुभकामना का पोस्टर WhatsApp पर भेजिए।",occ:"मौक़ा",msg:"संदेश",name:"आपका नाम",ph:"पोस्टर पर यही नाम छपेगा",photo:"अपनी फ़ोटो लगाएं (चाहें तो)",rmphoto:"फ़ोटो हटाएं",col:"रंग",size:"आकार",story:"स्टेटस",post:"चौकोर",send:"पोस्टर भेजें",save:"फ़ोन में सेव करें",priv:"आपका नाम और फ़ोटो आपके फ़ोन में ही रहते हैं, हम तक नहीं आते।",cal:"कैलेंडर",up:"आने वाले ख़ास दिन",today:"आज",tom:"कल",days:"दिन बाद",make:"पोस्टर बनाएं",wish:"शुभकामनाओं सहित",from:"की ओर से",note:"चांद और पंचांग के हिसाब से त्योहार की तारीख़ जगह-जगह एक दिन आगे-पीछे हो सकती है।",prev:"पिछला महीना",next:"अगला महीना",fail:"पोस्टर सेव नहीं हो पाया। फिर कोशिश करें।",saved:"पोस्टर सेव हो गया।",preview:"पोस्टर",nextUp:"आगे"},
en:{t:"Festivals and posters",sub:"Pick a day, add your name and send a greeting poster on WhatsApp.",occ:"Occasion",msg:"Message",name:"Your name",ph:"Printed on the poster",photo:"Add your photo (optional)",rmphoto:"Remove photo",col:"Colour",size:"Size",story:"Status",post:"Square",send:"Send the poster",save:"Save to phone",priv:"Your name and photo stay on your phone. They are not sent to us.",cal:"Calendar",up:"Coming up",today:"Today",tom:"Tomorrow",days:"days to go",make:"Make a poster",wish:"With best wishes",from:"From",note:"Festivals set by the Moon can fall a day earlier or later in some places.",prev:"Previous month",next:"Next month",fail:"The poster could not be saved. Please try again.",saved:"Poster saved.",preview:"Poster",nextUp:"Next"}};
/* background, text, accent */
const COL=[["#a63a1e","#fff6e6","#ffc24a"],["#091b44","#fff6e6","#ff8a4c"],["#2c6a3a","#fff6e6","#ffd36b"],["#f5b02e","#2b1608","#a02c12"],["#6d1a45","#fff6e6","#ffb765"],["#fff6e6","#2b1608","#b23a12"]];
const LOC=l=>l==="hi"?"hi-IN":"en-IN";
const istDay=()=>new Date(Date.now()+19800000).toISOString().slice(0,10);
const noon=k=>new Date(k+"T12:00:00Z"), key=d=>d.toISOString().slice(0,10);
const fmt=(k,l,o)=>noon(k).toLocaleDateString(LOC(l),{timeZone:"UTC",...o});
const plus=(k,n)=>{const d=noon(k);d.setUTCDate(d.getUTCDate()+n);return key(d)};
const on=k=>[MOVING[k],FIXED[k.slice(5)]].filter(Boolean);
function upcoming(n,from){const o=[];let k=from||istDay();for(let i=0;i<200&&o.length<n;i++,k=plus(k,1)){const f=on(k)[0];if(f)o.push({k,f,in:Math.round((noon(k)-noon(istDay()))/864e5)})}return o}
const inDays=(n,l)=>n===0?S[l].today:n===1?S[l].tom:l==="hi"?n+" "+S.hi.days:n+" "+S.en.days;
const esc=v=>String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

/* The person's poster. Kept only in this page's memory. */
const P={k:"",occ:0,msg:null,name:"",photo:null,c:0,f:"story"};
let month="", lang="hi";
const choices=()=>on(P.k).concat(ANY), cur=()=>choices()[P.occ]||ANY[0], i=()=>lang==="hi"?0:1;

function page(l){
  lang=l; const s=S[l];
  if(!P.k){const q=new URLSearchParams(location.search).get("d");P.k=/^\d{4}-\d\d-\d\d$/.test(q||"")&&!isNaN(noon(q))?q:istDay()}
  if(!month) month=P.k.slice(0,7);
  return `<section class="shead"><h1>${esc(s.t)}</h1></section><p class="dek" style="margin:6px 0 18px">${esc(s.sub)}</p>
  <div class="studio" id="studio"><div class="pv"><canvas id="pcv" role="img" aria-label="${esc(s.preview)}"></canvas></div>
  <form class="ctl" id="pform"><p class="pday" id="pday"></p>
    <label>${esc(s.occ)}<select id="pocc"></select></label>
    <label>${esc(s.name)}<input id="pname" type="text" maxlength="30" autocomplete="name" placeholder="${esc(s.ph)}" value="${esc(P.name)}"></label>
    <label>${esc(s.msg)}<textarea id="pmsg" rows="2" maxlength="110"></textarea></label>
    <div class="prow"><fieldset><legend>${esc(s.col)}</legend><div class="sws">${COL.map((c,n)=>`<label class="sw" style="--a:${c[0]};--b:${c[2]}"><input type="radio" name="pc" value="${n}" ${n===P.c?"checked":""} aria-label="${esc(s.col)} ${n+1}"><span></span></label>`).join("")}</div></fieldset>
    <fieldset><legend>${esc(s.size)}</legend><div class="seg">${["story","post"].map(f=>`<label><input type="radio" name="pf" value="${f}" ${f===P.f?"checked":""}><span>${esc(s[f])}</span></label>`).join("")}</div></fieldset></div>
    <label>${esc(s.photo)}<input id="pphoto" type="file" accept="image/*"></label><button type="button" class="lnk" id="prm" hidden>${esc(s.rmphoto)}</button>
    <div class="pbtn"><button type="submit" class="btn wa">${esc(s.send)}</button><button type="button" class="btn" id="psave">${esc(s.save)}</button></div>
    <p class="meta" id="pst" role="status"></p><p class="meta">${esc(s.priv)}</p></form></div>
  <div class="calw"><section><div class="sec"><h2>${esc(s.cal)}</h2></div><div class="cal" id="cal"></div></section>
  <section><div class="sec"><h2>${esc(s.up)}</h2></div><ul class="upn">${upcoming(6).map(u=>`<li><button type="button" data-d="${u.k}"><span class="em" aria-hidden="true">${u.f[2]}</span><span><b>${esc(u.f[i()])}</b><small>${esc(fmt(u.k,l,{weekday:"long",day:"numeric",month:"long"}))}</small></span><em>${esc(inDays(u.in,l))}</em></button></li>`).join("")}</ul><p class="meta">${esc(s.note)}</p></section></div>`;
}
function calendar(){
  const s=S[lang], [y,m]=month.split("-").map(Number), first=new Date(Date.UTC(y,m-1,1)), n=new Date(Date.UTC(y,m,0)).getUTCDate(), t=istDay();
  const wd=Array.from({length:7},(_,d)=>{const x=new Date(Date.UTC(2023,0,1+d));return `<span class="wd" aria-hidden="true">${x.toLocaleDateString(LOC(lang),{weekday:"short",timeZone:"UTC"})}</span>`}).join("");
  let h="";for(let d=1;d<=n;d++){const k=month+"-"+String(d).padStart(2,"0"),f=on(k)[0];
    h+=`<button type="button" data-d="${k}" class="${f?"sp":""}${k===t?" now":""}" aria-pressed="${k===P.k}" aria-label="${esc(fmt(k,lang,{day:"numeric",month:"long"})+(f?": "+f[i()]:""))}"${d===1?` style="grid-column:${first.getUTCDay()+1}"`:""}><b>${d}</b>${f?`<span class="em">${f[2]}</span><small>${esc(f[i()])}</small>`:""}</button>`}
  document.getElementById("cal").innerHTML=`<div class="calh"><button type="button" data-m="-1" aria-label="${esc(s.prev)}">‹</button><h3>${esc(first.toLocaleDateString(LOC(lang),{month:"long",year:"numeric",timeZone:"UTC"}))}</h3><button type="button" data-m="1" aria-label="${esc(s.next)}">›</button></div><div class="calg">${wd}${h}</div>`;
}
const $=x=>document.getElementById(x);
function form(){
  $("pday").textContent=fmt(P.k,lang,{weekday:"long",day:"numeric",month:"long",year:"numeric"});
  $("pocc").innerHTML=choices().map((f,n)=>`<option value="${n}">${f[2]} ${esc(f[i()])}</option>`).join("");$("pocc").value=P.occ;
  $("pmsg").value=P.msg===null?cur()[3+i()]:P.msg; $("prm").hidden=!P.photo; $("pst").textContent="";
}
function pick(k,scroll){P.k=k;P.occ=0;P.msg=null;month=k.slice(0,7);form();calendar();draw();
  if(scroll){const e=$("studio");e.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth",block:"start"})}}
function wire(){
  form();calendar();draw();
  $("cal").onclick=e=>{const b=e.target.closest("button");if(!b)return;
    if(b.dataset.m){const d=noon(month+"-15");d.setUTCMonth(d.getUTCMonth()+ +b.dataset.m);month=key(d).slice(0,7);calendar();$("cal").querySelector(`[data-m="${b.dataset.m}"]`).focus()}else pick(b.dataset.d,1)};
  document.querySelector(".upn").onclick=e=>{const b=e.target.closest("[data-d]");if(b)pick(b.dataset.d,1)};
  $("pocc").onchange=e=>{P.occ=+e.target.value;P.msg=null;form();draw()};
  $("pname").oninput=e=>{P.name=e.target.value.trim();draw()};
  $("pmsg").oninput=e=>{P.msg=e.target.value;draw()};
  $("pform").onchange=e=>{if(e.target.name==="pc"){P.c=+e.target.value;draw()}if(e.target.name==="pf"){P.f=e.target.value;draw()}};
  $("pphoto").onchange=e=>{const f=e.target.files[0];if(!f)return;const im=new Image();im.onload=()=>{P.photo=im;$("prm").hidden=false;draw()};im.src=URL.createObjectURL(f)};
  $("prm").onclick=()=>{P.photo=null;$("pphoto").value="";$("prm").hidden=true;draw()};
  $("pform").onsubmit=e=>{e.preventDefault();out(true)}; $("psave").onclick=()=>out(false);
}
function out(share){
  $("pcv").toBlob(async b=>{
    if(!b){$("pst").textContent=S[lang].fail;return}
    const name="newswalas-"+P.k+".png", file=new File([b],name,{type:"image/png"});
    if(share&&navigator.canShare&&navigator.canShare({files:[file]})){try{await navigator.share({files:[file]});return}catch(e){if(e.name==="AbortError")return}}
    const a=document.createElement("a");a.href=URL.createObjectURL(b);a.download=name;document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),6e4);$("pst").textContent=S[lang].saved;
  },"image/png");
}

/* ---- drawing ---- */
const logo=new Image(); logo.src="/brand/logo-word-dark.png"; logo.onload=()=>{if($("pcv"))draw()};
let tick=0, fonts=null;
function draw(){cancelAnimationFrame(tick);tick=requestAnimationFrame(()=>{if($("pcv"))paint($("pcv"))});
  if(!fonts&&document.fonts) fonts=Promise.all(['400 90px "Rozha One"','600 40px Mukta','800 40px Mukta'].map(f=>document.fonts.load(f,"शुभ Ab"))).then(()=>{if($("pcv"))paint($("pcv"))},()=>{})}
function lines(x,t,w){const o=[];let l="";for(const p of t.split(/\s+/)){const n=l?l+" "+p:p;if(l&&x.measureText(n).width>w){o.push(l);l=p}else l=n}if(l)o.push(l);return o}
/* Marigold garland hung across the top */
function toran(x,W,drop,c){
  const n=4,w=W/n;
  for(let a=0;a<n;a++)for(let j=0;j<=14;j++){const u=j/14,px=a*w+u*w,py=10+drop*4*u*(1-u);x.fillStyle=j%2?"#ff8a1f":"#ffc21f";x.beginPath();x.arc(px,py,drop*.13+5,0,7);x.fill();x.fillStyle="rgba(120,40,0,.28)";x.beginPath();x.arc(px,py,drop*.05+2,0,7);x.fill()}
  for(let a=0;a<=n;a++)for(let j=-1;j<2;j++){x.save();x.translate(a*w,12);x.rotate(j*.5);x.fillStyle="#3f8a45";x.beginPath();x.moveTo(0,0);x.quadraticCurveTo(drop*.24,drop*.5,0,drop*.95);x.quadraticCurveTo(-drop*.24,drop*.5,0,0);x.fill();x.restore()}
}
/* Rangoli rings around the symbol or photo */
function rangoli(x,cx,cy,r,ink,acc){
  x.save();x.translate(cx,cy);
  const ring=(n,R,l,w,col,fill)=>{x.fillStyle=x.strokeStyle=col;x.lineWidth=4;for(let a=0;a<n;a++){x.save();x.rotate(a/n*Math.PI*2);x.beginPath();x.moveTo(0,-R);x.quadraticCurveTo(w,-R-l*.5,0,-R-l);x.quadraticCurveTo(-w,-R-l*.5,0,-R);fill?x.fill():x.stroke();x.restore()}};
  ring(16,r*1.02,r*.3,r*.16,acc,1);ring(16,r*1.02,r*.44,r*.27,ink,0);
  x.fillStyle=ink;for(let a=0;a<32;a++){const g=a/32*Math.PI*2;x.beginPath();x.arc(Math.cos(g)*r*1.56,Math.sin(g)*r*1.56,a%2?4:8,0,7);x.fill()}
  x.restore();
}
/* Row of folk dancers holding hands, or lamps on days of tribute */
function row(x,W,y,h,ink,acc,quiet){
  const n=quiet?7:9,w=W/n;x.lineCap="round";x.lineJoin="round";
  for(let a=0;a<n;a++){const cx=w*(a+.5),up=a%2?h*.06:0;x.save();x.translate(cx,y-up);x.strokeStyle=x.fillStyle=ink;x.lineWidth=h*.035;
    if(quiet){x.beginPath();x.moveTo(-h*.3,-h*.22);x.quadraticCurveTo(0,h*.16,h*.3,-h*.22);x.closePath();x.fill();x.fillStyle=acc;x.beginPath();x.moveTo(0,-h*.72);x.quadraticCurveTo(h*.16,-h*.36,0,-h*.26);x.quadraticCurveTo(-h*.16,-h*.36,0,-h*.72);x.fill()}
    else{x.beginPath();x.arc(0,-h*.88,h*.08,0,7);x.fill();
      x.fillStyle=a%2?acc:ink;x.beginPath();x.moveTo(-h*.17,-h*.72);x.lineTo(h*.17,-h*.72);x.lineTo(0,-h*.5);x.closePath();x.fill();
      x.beginPath();x.moveTo(0,-h*.52);x.lineTo(h*.2,-h*.24);x.lineTo(-h*.2,-h*.24);x.closePath();x.fill();
      x.beginPath();x.moveTo(-h*.16,-h*.7);x.lineTo(-w*.5,-h*.5+(a%2?up:-h*.06+up));x.moveTo(h*.16,-h*.7);x.lineTo(w*.5,-h*.5+(a%2?up:-h*.06+up));
      x.moveTo(-h*.07,-h*.24);x.lineTo(-h*.13,0);x.moveTo(h*.07,-h*.24);x.lineTo(h*.13,0);x.stroke()}
    x.restore()}
}
function paint(cv){
  const st=P.f==="story",W=1080,H=st?1920:1080,x=cv.getContext("2d"),[bg,ink,acc]=COL[P.c],f=cur(),quiet=!!f[5];
  if(cv.width!==W||cv.height!==H){cv.width=W;cv.height=H}
  x.fillStyle=bg;x.fillRect(0,0,W,H);
  const cy=st?590:345,r=st?200:118,g=x.createRadialGradient(W/2,cy,0,W/2,cy,W*.75);g.addColorStop(0,"rgba(255,255,255,.2)");g.addColorStop(1,"rgba(255,255,255,0)");x.fillStyle=g;x.fillRect(0,0,W,H);
  if(!quiet) toran(x,W,st?120:58);
  x.textAlign="center";x.fillStyle=ink;x.font=`600 ${st?42:32}px Mukta,sans-serif`;x.fillText(fmt(P.k,lang,{weekday:"long",day:"numeric",month:"long",year:"numeric"}),W/2,st?235:118);
  rangoli(x,W/2,cy,r,ink,acc);
  if(P.photo){const q=P.photo,s=Math.max(2*r/q.width,2*r/q.height);x.save();x.beginPath();x.arc(W/2,cy,r*.98,0,7);x.clip();x.drawImage(q,W/2-q.width*s/2,cy-q.height*s/2,q.width*s,q.height*s);x.restore();x.strokeStyle=ink;x.lineWidth=8;x.beginPath();x.arc(W/2,cy,r*.98,0,7);x.stroke()}
  x.textBaseline="middle";x.fillStyle=ink;const es=P.photo?r*.62:r*1.15;x.font=`${es}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif`;x.fillText(f[2],W/2+(P.photo?r*.86:0),cy+(P.photo?r*.8:es*.06));x.textBaseline="alphabetic";
  let fs=st?138:94,T;for(;;){x.font=`400 ${fs}px "Rozha One",serif`;T=lines(x,f[i()],W-130);if((T.length<=2&&T.every(l=>x.measureText(l).width<=W-120))||fs<56)break;fs-=6}
  let y=(st?1040:618)+(T.length<2?(st?40:26):0);x.fillStyle=acc;for(const l of T){x.fillText(l,W/2,y);y+=fs*1.12}
  const msg=(P.msg===null?f[3+i()]:P.msg).trim();x.fillStyle=ink;const ms=st?52:38;x.font=`600 ${ms}px Mukta,sans-serif`;y+=st?-6:-14;for(const l of lines(x,msg,W-170).slice(0,st?3:2)){x.fillText(l,W/2,y);y+=ms*1.36}
  if(P.name){y+=st?34:12;x.font=`600 ${st?34:26}px Mukta,sans-serif`;x.globalAlpha=.85;x.fillText(quiet?(lang==="hi"?P.name+" "+S.hi.from:S.en.from+" "+P.name):S[lang].wish,W/2,y);x.globalAlpha=1;
    if(!quiet){let ns=st?80:56;do{x.font=`400 ${ns}px "Rozha One",serif`;ns-=4}while(x.measureText(P.name).width>W-140&&ns>30);x.fillStyle=acc;x.fillText(P.name,W/2,y+(st?86:60))}}
  const fh=st?112:80;if(st)row(x,W,H-fh-34,190,ink,acc,quiet);
  x.fillStyle="#091b44";x.fillRect(0,H-fh,W,fh);x.fillStyle="#fd5302";x.fillRect(0,H-fh,W,6);
  if(logo.complete&&logo.naturalWidth){const lh=st?40:30,lw=lh*logo.naturalWidth/logo.naturalHeight;x.drawImage(logo,48,H-fh/2-lh/2+3,lw,lh)}
  x.fillStyle="#fff6e6";x.textAlign="right";x.font=`600 ${st?34:26}px Mukta,sans-serif`;x.fillText("newswalas.com",W-48,H-fh/2+(st?14:11));
}
return {page,wire,on,upcoming,inDays,fmt,today:istDay,str:l=>S[l],reset(k){P.k=k||"";P.occ=0;P.msg=null;month=""}};
})();

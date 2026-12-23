/* Reads stories aloud. Stories recorded in the Newswalas voice (pipeline/voice.py) are played from /audio/, listed in
   /audio/index.json. Anything else (archive stories, other languages) falls back to the phone's or computer's own voice (Web Speech API).
   Used by site/index.html (one story, or a bulletin of many) and by the plain story pages written by
   pipeline/sitegen.py, where any [data-listen-page] button reads the page's article.
   NWListen.play([{h, text, lang, label, id, brief}], start) opens the small player at the foot of the screen. id finds the recording;
   brief plays only its headline and summary. */
(function(){
  const synth=window.speechSynthesis, tts=!!(synth&&window.SpeechSynthesisUtterance), ok=tts||!!window.Audio;
  let REC={}, au=null, cur="";  /* REC: story id -> language -> [file, seconds of headline and summary, seconds in all] */
  fetch("/audio/index.json?v="+Math.floor(Date.now()/3e5)).then(r=>r.ok?r.json():{}).then(d=>{REC=d||{}}).catch(()=>{});
  const rec=n=>window.Audio&&n&&n.id&&REC[n.id]&&REC[n.id][n.lang];
  const TXT={
    hi:{prev:"पिछली ख़बर",next:"अगली ख़बर",play:"सुनें",pause:"रोकें",close:"बंद करें",end:"बुलेटिन पूरा हुआ",player:"ख़बरें सुनें",ai:"AI आवाज़",
      none:"इस ब्राउज़र में सुनने की सुविधा नहीं है। Chrome या Safari में खोलकर देखें।",
      voice:"आपके फ़ोन में इस भाषा की आवाज़ नहीं है। फ़ोन की सेटिंग में Text-to-speech से जोड़ सकते हैं।"},
    en:{prev:"Previous story",next:"Next story",play:"Listen",pause:"Pause",close:"Close",end:"End of the bulletin",player:"Listen to the news",ai:"AI voice",
      none:"This browser cannot read stories aloud. Try Chrome or Safari.",
      voice:"Your device has no voice for this language. You can add one under Text-to-speech in its settings."}};
  const t=k=>TXT[document.documentElement.lang==="hi"?"hi":"en"][k];
  const I={prev:"M6 5h2.5v14H6zM20 5v14l-10-7z",next:"M15.5 5H18v14h-2.5zM4 5l10 7-10 7z",play:"M7 4.5v15l13-7.5z",pause:"M6 5h4v14H6zM14 5h4v14h-4z",close:"M6.4 5 5 6.4 10.6 12 5 17.6 6.4 19 12 13.4 17.6 19 19 17.6 13.4 12 19 6.4 17.6 5 12 10.6z"};
  const ic=k=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${I[k]}"/></svg>`;
  let list=[], at=0, part=0, on=false, run=0, bar=null, keep=null;
  const subs=[];

  function css(){
    const s=document.createElement("style");
    s.textContent=`#nwl{position:fixed;z-index:58;left:12px;right:12px;bottom:16px;max-width:560px;margin:0 auto;display:flex;align-items:center;gap:4px;padding:8px 8px 8px 16px;border-radius:16px;background:#091b44;color:#fff;box-shadow:0 0 0 2px #ffb52e,0 10px 30px rgba(0,0,0,.35);font-size:15px;line-height:1.35}
#nwl[hidden]{display:none}#nwl div{flex:1;min-width:0}#nwl small{display:block;font-size:12px;color:#ffcf70}#nwl b{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#nwl button{flex:none;width:44px;height:44px;border:0;border-radius:50%;background:none;color:#fff;display:grid;place-items:center;cursor:pointer;padding:0}#nwl button svg{width:22px;height:22px;fill:currentColor}
#nwl .pp{background:#ffb52e;color:#091b44}#nwl button:focus-visible{outline:3px solid #fff;outline-offset:2px}#nwl.one .st{display:none}#nwl.msg b{white-space:normal}#nwl.msg .st,#nwl.msg .pp{display:none}
@media(max-width:760px){#nwl{bottom:calc(78px + env(safe-area-inset-bottom))}}`;
    document.head.appendChild(s);
  }
  function ui(){
    if(!bar){
      css(); bar=document.createElement("section"); bar.id="nwl"; document.body.appendChild(bar);
      bar.addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;({prev:()=>step(-1),next:()=>step(1),pp:toggle,close:stop})[b.dataset.k]()});
      bar.innerHTML=`<div role="status"><small></small><b></b></div><button class="st" data-k="prev">${ic("prev")}</button><button class="pp" data-k="pp"></button><button class="st" data-k="next">${ic("next")}</button><button data-k="close">${ic("close")}</button>`;
    }
    bar.hidden=false; bar.setAttribute("aria-label",t("player"));
    for(const k of ["prev","next","close"]) bar.querySelector(`[data-k=${k}]`).setAttribute("aria-label",t(k));
  }
  function paint(msg){
    ui();
    const n=list[at]||{}, pp=bar.querySelector(".pp");
    bar.className=msg?"msg":list.length<2?"one":"";
    bar.querySelector("small").textContent=msg?"":[n.label,list.length>1?(at+1)+"/"+list.length:"",rec(n)?t("ai"):""].filter(Boolean).join(" · ");
    bar.querySelector("b").textContent=msg||n.h||"";
    pp.innerHTML=ic(on?"pause":"play"); pp.setAttribute("aria-label",t(on?"pause":"play"));
    tell();
  }
  const tell=()=>subs.forEach(f=>f({on,at,list}));

  /* Short pieces: long texts are cut off after some seconds in Chrome */
  function pieces(n){
    const out=[];
    for(let s of (n.h+"। "+(n.text||"")).replace(/([।!?]|\.(?=\s))\s*/g,"$1\n").split("\n")){
      s=s.trim();
      while(s.length>200){let c=s.lastIndexOf(",",200);if(c<60)c=s.lastIndexOf(" ",200);if(c<60)c=200;out.push(s.slice(0,c+1));s=s.slice(c+1).trim()}
      if(/[^\s।.!?]/.test(s)) out.push(s);
    }
    return out;
  }
  const code=v=>v.lang.toLowerCase().replace("_","-").split("-")[0];
  /* The best voice the device has: an Indian one, and a natural or online one before the old robotic one */
  const good=v=>(/-in$/i.test(v.lang.replace("_","-"))?4:0)+(/natural|neural|premium|enhanced|google|siri/i.test(v.name)?2:0)+(v.localService?0:1)-(/espeak|compact|eloquence/i.test(v.name)?4:0);
  function after(){  /* one story is over */
    part=0;
    if(at<list.length-1){at++;speak()}
    else{on=false;const many=list.length>1;at=0;many?paint(t("end")):paint()}
  }
  function quiet(){run++;clearTimeout(keep);if(tts)synth.cancel();if(au)au.pause()}
  function rewind(){part=0;cur=""}
  function playRec(n,r){
    const me=run, src="/audio/"+r[0], stopAt=n.brief&&r[1]?r[1]-.3:0;
    /* One element for the whole bulletin: iPhones let it go on to the next story because the reader's tap started it */
    if(!au){au=new Audio();au.preload="auto"}
    let over=false;
    const fail=()=>{if(me!==run||!on||over)return;over=true;delete REC[n.id];speak()};  /* the phone's own voice takes over */
    const done=()=>{if(me!==run||!on||over)return;over=true;cur="";after()};
    au.onended=done; au.onerror=fail;
    au.ontimeupdate=()=>{if(stopAt&&au.currentTime>=stopAt){au.pause();done()}};
    au.onpause=()=>{if(me===run&&on&&!over&&!au.ended&&!(stopAt&&au.currentTime>=stopAt))pause()};  /* a call, or headphones pulled out */
    if(cur!==src){au.src=src;cur=src}
    const p=au.play(); if(p) p.catch(e=>{if(e.name==="NotAllowedError"){if(me===run&&on)pause()}else if(e.name!=="AbortError")fail()});
    if(navigator.mediaSession&&window.MediaMetadata){
      const m=navigator.mediaSession;
      m.metadata=new MediaMetadata({title:n.h,artist:"Newswalas",album:n.label||"",artwork:[{src:"/brand/favicon-64.png",sizes:"64x64",type:"image/png"}]});
      const set=(k,f)=>{try{m.setActionHandler(k,f)}catch(e){}};
      set("play",()=>{if(!on)toggle()}); set("pause",pause);
      set("nexttrack",list.length>1?()=>step(1):null); set("previoustrack",list.length>1?()=>step(-1):null);
    }
  }
  function speak(){
    quiet();
    const n=list[at], r=rec(n);
    if(r){paint();playRec(n,r);return}
    if(!tts){on=false;paint(t("none"));return}
    const me=run, P=pieces(n), voices=synth.getVoices(), v=voices.filter(x=>code(x)===n.lang).sort((a,b)=>good(b)-good(a));
    if(voices.length&&!v.length){on=false;paint(t("voice"));return}
    const say=()=>{
      if(me!==run||!on) return;
      if(part>=P.length){after();return}
      const u=new SpeechSynthesisUtterance(P[part]);
      u.lang=n.lang+"-IN"; u.rate=.95; if(v.length) u.voice=v[0];
      u.onstart=()=>{if(me===run)clearTimeout(keep)};
      u.onend=()=>{if(me===run&&on){part++;say()}};
      u.onerror=e=>{if(me!==run||e.error==="interrupted"||e.error==="canceled")return;clearTimeout(keep);on=false;paint(t("voice"))};
      window.__nwu=u;  /* Chrome drops the end event if the utterance is garbage collected */
      synth.speak(u);
    };
    paint();
    keep=setTimeout(()=>{if(me===run&&on){run++;on=false;synth.cancel();paint(t("voice"))}},8000);
    say();
  }
  function play(items,start){
    if(!items.length) return;
    list=items; at=start||0; rewind();
    if(!ok){on=false;paint(t("none"));return}
    on=true; speak();
  }
  function pause(){on=false;quiet();if(bar)paint()}
  function toggle(){if(!list.length)return;if(on)pause();else if(!ok)paint(t("none"));else{on=true;speak()}}
  function step(d){if(!list.length)return;at=(at+d+list.length)%list.length;rewind();if(on)speak();else paint()}
  function stop(){on=false;quiet();rewind();list=[];at=0;if(bar)bar.hidden=true;tell()}
  if(tts){synth.getVoices();window.addEventListener("pagehide",()=>synth.cancel())}

  document.addEventListener("click",e=>{
    if(!e.target.closest("[data-listen-page]")) return;
    if(list.length){toggle();return}
    const a=document.querySelector("article")||document.querySelector("main"), h=a.querySelector("h1");
    play([{h:h?h.textContent:document.title,lang:(document.documentElement.lang||"hi").split("-")[0],label:"Newswalas",
      id:decodeURIComponent(location.pathname.split("/").pop()).replace(/\.html$/,""),
      text:[...a.querySelectorAll("p")].filter(p=>!p.matches(".meta,.cap,.langs,.hn,.kick")&&!p.closest("form,.share")).map(p=>p.textContent).join(" ")}]);
  });
  window.NWListen={play,pause,toggle,step,stop,ok,active:()=>on,state:()=>({on,at,list}),on:f=>subs.push(f)};
})();

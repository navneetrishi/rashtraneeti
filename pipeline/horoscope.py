"""Daily rashifal for the 12 signs: text, site pages and the sign-up form.

Text comes from data/horoscope.json, written ahead by Claude (see HOROSCOPE.md):
    {"2026-12-24": {"aries": ["हिन्दी", "English"], ... all 12 signs}, ...}
New days arrive as inbox/horoscope-<anything>.json in the same shape. A day nobody has written gets text from the
bank below, chosen by the Moon's house from each sign, so the page and the emails never stop.

The rest of a sign's page (work, money, love, family, health, studies, planets, do and do not) is put together by
detail() from rashifal_bank.py, from where the Moon and planets are that day.

build() writes site/horoscope.js (read by site/index.html for /astrology/) and a plain page per sign,
site/astrology/<sign>.html. pipeline/send_horoscope.py emails the same text to subscribers.

    python pipeline/horoscope.py check <file>     checks a file of new days before it is pushed
"""
import datetime as dt
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import astro  # noqa: E402
import rashifal_bank as B  # noqa: E402
import sitegen  # noqa: E402

ROOT, SITE, esc = sitegen.ROOT, sitegen.SITE, sitegen.esc
DATA = os.path.join(ROOT, "data", "horoscope.json")
INBOX = os.path.join(ROOT, "inbox", "horoscope-*.json")
SIGN = {s[0]: s for s in astro.SIGNS}
MIN_WORDS, MAX_WORDS = 25, 160

# ---------------------------------------------------------------- text bank
# Two versions for each house the Moon can be in, counted from the reader's sign (1 = Moon in the sign itself).
BANK = {
    1: [("आज मन की सुनेंगे तो काम आसान होंगे। लोग आपकी बात पर ध्यान देंगे, इसलिए जो कहना है साफ़ कहें। भावनाओं में आकर कोई बड़ा वादा न करें।",
         "Trust your own judgement today and work will feel lighter. People are listening, so say what you mean clearly. Avoid making a big promise on emotion alone."),
        ("दिन आपके मूड के हिसाब से चलेगा। सुबह का वक़्त अपने लिए निकालें, फिर ज़रूरी काम निपटाएं। घर के लोगों का साथ हौसला देगा।",
         "The day follows your mood. Keep the morning for yourself, then take up what matters most. Support from family lifts your confidence.")],
    2: [("पैसों के हिसाब-किताब के लिए अच्छा दिन है। ख़र्च लिख लेंगे तो बचत का रास्ता दिखेगा। बोलते समय शब्द सोचकर चुनें, घर में माहौल अच्छा रहेगा।",
         "A useful day to look at your money. Write down what you spend and a way to save will show itself. Choose your words with care and home stays pleasant."),
        ("परिवार और पैसा, आज दोनों पर ध्यान रहेगा। रुकी हुई रक़म की बात आगे बढ़ाएं। उधार देने से पहले एक बार और सोच लें।",
         "Family and money both ask for attention. Follow up on a payment that is stuck. Think twice before you lend.")],
    3: [("हिम्मत और मेहनत का दिन है। जो फ़ोन या मुलाक़ात टल रही थी, आज कर लें। भाई-बहन या दोस्त से काम की मदद मिल सकती है।",
         "A day for courage and effort. Make the call or hold the meeting you have been putting off. A sibling or friend may help with something practical."),
        ("आपकी पहल रंग लाएगी। छोटी यात्रा या नई बातचीत से फ़ायदा हो सकता है। एक साथ कई काम न पकड़ें।",
         "Taking the first step pays off. A short trip or a new conversation can be useful. Do not start too many things at once.")],
    4: [("मन थोड़ा भारी रह सकता है, इसलिए रफ़्तार धीमी रखें। घर के काम और आराम को वक़्त दें। बड़ा फ़ैसला एक-दो दिन टाल दें तो बेहतर।",
         "You may feel a little heavy, so slow the pace. Give time to home and rest. A big decision can wait a day or two."),
        ("घर की कोई बात ध्यान मांगेगी। बहस की जगह बैठकर सुनें, आधी परेशानी वहीं कम होगी। नींद पूरी करें।",
         "Something at home needs your attention. Listen instead of arguing and half the trouble eases. Get enough sleep.")],
    5: [("नए आइडिया आएंगे, उन्हें लिख लें। बच्चों या पढ़ाई से जुड़ी बात में मन लगेगा। जल्दी मुनाफ़े के चक्कर में पैसा न लगाएं।",
         "New ideas come today, so write them down. Children or studies hold your interest. Do not put money into anything that promises quick profit."),
        ("दिल की बात कहने के लिए ठीक दिन है। कोई पुराना शौक़ फिर शुरू करें, मन हल्का होगा। काम में ध्यान भटकने न दें।",
         "A fair day to say what is in your heart. Pick up an old hobby and you will feel lighter. Keep your focus at work.")],
    6: [("मुश्किल काम आज निपट सकते हैं। जो आपसे आगे निकलना चाहते हैं, उन्हें अपने काम से जवाब दें। खाने-पीने में सादगी रखें।",
         "Difficult tasks can get done today. Answer rivals with your work, not words. Keep your meals simple."),
        ("अटके काम की लिस्ट बनाएं और एक-एक कर ख़त्म करें। नौकरी में मेहनत दिखेगी। छोटी थकान को नज़रअंदाज़ न करें।",
         "List what is pending and finish it one by one. Your effort shows at work. Do not ignore small signs of tiredness.")],
    7: [("साझेदारी और रिश्तों का दिन है। जीवनसाथी या पार्टनर के साथ खुलकर बात करें। किसी नए इंसान से मुलाक़ात काम आ सकती है।",
         "Today is about partnerships. Talk openly with your spouse or partner. Meeting someone new may prove useful."),
        ("अकेले की जगह साथ मिलकर काम करें, नतीजा बेहतर होगा। लोगों से तारीफ़ मिल सकती है। सामने वाले की बात भी मानें।",
         "Work with others and the result improves. Praise may come your way. Give the other person's view some room.")],
    8: [("आज संभलकर चलें। गाड़ी, पैसे और काग़ज़ात में जल्दबाज़ी न करें। चुपचाप अपना काम करते रहें, शाम तक मन हल्का होगा।",
         "Go carefully today. Do not hurry with driving, money or paperwork. Keep to your own work quietly and the evening feels easier."),
        ("छोटी बात पर मन परेशान हो सकता है। तुरंत जवाब देने की जगह थोड़ा रुकें। नया काम शुरू करने के लिए एक-दो दिन इंतज़ार करें।",
         "Small things may bother you. Pause before you reply. Wait a day or two before starting something new.")],
    9: [("बड़ों की सलाह आज काम आएगी। पढ़ाई, यात्रा या पूजा-पाठ में मन लगेगा। नतीजे धीरे आएंगे, भरोसा बनाए रखें।",
         "Advice from elders helps today. Studies, travel or prayer hold your interest. Results come slowly, so keep faith."),
        ("कुछ नया सीखने का मौक़ा मिलेगा। पिता या गुरु से बात करें, रास्ता साफ़ होगा। थकान से बचने के लिए प्लान हल्का रखें।",
         "You get a chance to learn something new. Talk to your father or a mentor and the way becomes clearer. Keep the plan light.")],
    10: [("काम में पहचान मिलने का दिन है। ज़रूरी मीटिंग या इंटरव्यू की तैयारी पूरी रखें। घर और दफ़्तर, दोनों को वक़्त दें।",
          "A day to be noticed for your work. Be fully prepared for a meeting or interview. Leave time for home as well."),
         ("आपकी ज़िम्मेदारी बढ़ सकती है और भरोसा भी। अधूरा काम पहले ख़त्म करें। सीनियर से सीधी बात करना अच्छा रहेगा।",
          "Responsibility may grow, and trust with it. Finish what is incomplete first. Speaking directly to a senior helps.")],
    11: [("दोस्तों और जान-पहचान से फ़ायदा हो सकता है। कोई पुरानी इच्छा पूरी होने की तरफ़ बढ़ेगी। ख़ुशी में ख़र्च ज़्यादा न कर दें।",
          "Friends and contacts can bring gains. An old wish moves closer. Do not overspend in the good mood."),
         ("मेहनत का फल दिखने लगेगा। लोगों से मिलें, अपनी बात रखें। आज किसी की मदद करेंगे तो आगे काम आएगी।",
          "Effort begins to show results. Meet people and put your point forward. Help you give today comes back later.")],
    12: [("ख़र्च और भागदौड़ बढ़ सकती है, इसलिए दिन का प्लान पहले बना लें। अकेले में थोड़ा वक़्त बिताएं। किसी को अपनी निजी बात बताने से पहले सोचें।",
          "Spending and running around may increase, so plan the day early. Spend some time by yourself. Think before sharing something private."),
         ("आराम की ज़रूरत महसूस होगी। पुराना काम समेटें, नया कल पर छोड़ें। दूर रहने वाले किसी अपने से बात करके अच्छा लगेगा।",
          "You will feel the need to rest. Wrap up old work and leave new work for later. A talk with someone far away does you good.")],
}
MOOD = {**{h: ("अच्छा दिन", "Good day") for h in (1, 3, 6, 7, 10, 11)}, **{h: ("मिला-जुला दिन", "Mixed day") for h in (2, 5, 9)},
        **{h: ("संभलकर चलें", "Go carefully") for h in (4, 8, 12)}}
COLOURS = [("लाल", "Red"), ("सफ़ेद", "White"), ("हरा", "Green"), ("पीला", "Yellow"), ("नीला", "Blue"), ("गुलाबी", "Pink"), ("नारंगी", "Orange"),
           ("आसमानी", "Sky blue"), ("क्रीम", "Cream")]


def today():
    return dt.datetime.now(astro.IST).date()


def written():
    return json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}


def problems(days):
    """What is wrong with a {date: {sign: [hi, en]}} object, as a list of sentences. Empty if it is fine."""
    out = []
    if not isinstance(days, dict) or not days:
        return ["not an object of days"]
    for d, signs in days.items():
        try:
            dt.date.fromisoformat(d)
        except ValueError:
            out.append(f"{d}: not a date")
            continue
        for k in astro.KEYS:
            t = signs.get(k) if isinstance(signs, dict) else None
            if not (isinstance(t, list) and len(t) == 2 and all(isinstance(x, str) for x in t)):
                out.append(f"{d} {k}: needs [Hindi, English]")
                continue
            for x, lang in zip(t, ("Hindi", "English")):
                n = len(x.split())
                if not MIN_WORDS <= n <= MAX_WORDS:
                    out.append(f"{d} {k}: {lang} has {n} words, needs {MIN_WORDS} to {MAX_WORDS}")
            if not re.search("[\u0900-\u097f]", t[0]) or re.search("[\u0900-\u097f]", t[1]):
                out.append(f"{d} {k}: Hindi must come first, then English")
    return out


def ingest(log=print):
    """Move inbox/horoscope-*.json into data/horoscope.json. Returns a list of errors."""
    files, errors = sorted(glob.glob(INBOX)), []
    if not files:
        return errors
    days = written()
    for f in files:
        try:
            new = json.load(open(f, encoding="utf-8"))
            bad = problems(new)
        except ValueError as e:
            new, bad = {}, [str(e)]
        if bad:
            errors.append(f"{os.path.basename(f)}: {'; '.join(bad[:5])}")
            log("  ! horoscope skipped:", errors[-1])
        else:
            days.update(new)
            log(f"  + horoscope for {', '.join(sorted(new))}")
        os.remove(f)
    keep = (today() - dt.timedelta(days=30)).isoformat()
    days = {d: days[d] for d in sorted(days) if d >= keep}
    with open(DATA, "w", encoding="utf-8") as fh:
        json.dump(days, fh, ensure_ascii=False, indent=1)
    return errors


def for_day(date, days=None):
    """Everything shown for one date: {"moon", "nak", "tithi", "s": {sign: {"t": [hi, en], "mood", "colour", "n"}}}."""
    days = written() if days is None else days
    f, own = astro.day(date), days.get(date.isoformat()) or {}
    signs = {}
    for i, k in enumerate(astro.KEYS):
        h = f["house"][k]
        text = own.get(k)
        if not text:
            text = list(BANK[h][date.toordinal() % 2])
        seed = date.toordinal() + i * 5 + h
        signs[k] = {"t": text, "mood": MOOD[h], "colour": COLOURS[seed % 9], "n": seed * 2 % 9 + 1}
    return {"moon": [SIGN[f["moon"]][2], SIGN[f["moon"]][1]], "nak": f["nakshatra"][::-1], "tithi": f["tithi"][::-1], "s": signs,
            "v": date.toordinal() % 2, "m": astro.KEYS.index(f["moon"]), "p": f["planets"],
            "until": [date_text(f["leaves"], g) for g in ("hi", "en")]}


# ---------------------------------------------------------------- the detailed page
ORD_HI = ["पहले", "दूसरे", "तीसरे", "चौथे", "पांचवें", "छठे", "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें"]
ORD_EN = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th", "11th", "12th"]
HEADS = {"moon": ("आज का ग्रह योग", "The sky today"), "planets": ("ग्रह क्या कहते हैं", "What the planets say"), "dos": ("आज क्या करें, क्या न करें", "Do and do not today"),
         "do": ("करें", "Do"), "dont": ("न करें", "Do not")}
ORDER = ["career", "money", "love", "family", "health", "students"]


def detail(k, day, lang):
    """The detailed prediction as HTML. DETAIL_JS below does the same in the browser: keep the two in step."""
    i, me = 0 if lang == "hi" else 1, astro.KEYS.index(k)
    house = lambda sign: (sign - me) % 12
    name = lambda n: astro.SIGNS[n][2 - i]
    h = house(day["m"])
    tone = B.TONE["good" if h + 1 in (1, 3, 6, 7, 10, 11) else "mixed" if h + 1 in (2, 5, 9) else "care"][i]
    if lang == "hi":
        sky = f"आज चंद्रमा {name(day['m'])} राशि में है, जो {name(me)} से {ORD_HI[h]} घर में पड़ती है। यह घर {B.THEME[h][0]} से जुड़ा माना जाता है। {tone} चंद्रमा {day['until'][0]} तक इसी राशि में रहेगा।"
        line = lambda p, s: f"{p['h'][0]} {name(s)} राशि में, आपसे {ORD_HI[house(s)]} घर में है। यह {p['t'][house(s)][0]}"
    else:
        sky = f"The Moon is in {name(day['m'])} today, the {ORD_EN[h]} house from {name(me)}. This house is linked to {B.THEME[h][1]}. {tone} The Moon stays in this sign until {day['until'][1]}."
        line = lambda p, s: f"{p['h'][1]} is in {name(s)}, your {ORD_EN[house(s)]} house. It {p['t'][house(s)][1]}"
    out = [(HEADS["moon"][i], f"<p>{esc(sky)}</p>")]
    out += [(B.SECTIONS[c]["h"][i], f"<p>{esc(B.SECTIONS[c]['t'][h][day['v']][i])}</p>") for c in ORDER]
    out.append((HEADS["planets"][i], "<ul>" + "".join(f"<li>{esc(line(B.PLANETS[p], s))}</li>" for p, s in day["p"].items()) + "</ul>"))
    do, dont = B.DOS[h][i]
    out.append((HEADS["dos"][i], f"<p><b>{HEADS['do'][i]}:</b> {esc(do)}</p><p><b>{HEADS['dont'][i]}:</b> {esc(dont)}</p>"))
    return "".join(f"<h3>{a}</h3>{b}" for a, b in out)


DETAIL_JS = """HORO.detail=function(key,d,i){
var H=HORO,B=H.bank,D=H.days[d],me=H.signs.findIndex(function(s){return s[0]===key}),house=function(s){return (s-me+12)%12},name=function(n){return H.signs[n][2-i]},
h=house(D.m),tone=B.tone[[1,3,6,7,10,11].indexOf(h+1)>=0?"good":[2,5,9].indexOf(h+1)>=0?"mixed":"care"][i],
sky=i?"The Moon is in "+name(D.m)+" today, the "+B.ord[1][h]+" house from "+name(me)+". This house is linked to "+B.theme[h][1]+". "+tone+" The Moon stays in this sign until "+D.until[1]+"."
:"आज चंद्रमा "+name(D.m)+" राशि में है, जो "+name(me)+" से "+B.ord[0][h]+" घर में पड़ती है। यह घर "+B.theme[h][0]+" से जुड़ा माना जाता है। "+tone+" चंद्रमा "+D.until[0]+" तक इसी राशि में रहेगा।",
line=function(p,s){return i?p.h[1]+" is in "+name(s)+", your "+B.ord[1][house(s)]+" house. It "+p.t[house(s)][1]:p.h[0]+" "+name(s)+" राशि में, आपसे "+B.ord[0][house(s)]+" घर में है। यह "+p.t[house(s)][0]},
o=[[B.heads.moon[i],"<p>"+sky+"</p>"]];
B.order.forEach(function(c){o.push([B.sections[c].h[i],"<p>"+B.sections[c].t[h][D.v][i]+"</p>"])});
o.push([B.heads.planets[i],"<ul>"+Object.keys(D.p).map(function(p){return "<li>"+line(B.planets[p],D.p[p])+"</li>"}).join("")+"</ul>"]);
o.push([B.heads.dos[i],"<p><b>"+B.heads.do[i]+":</b> "+B.dos[h][i][0]+"</p><p><b>"+B.heads.dont[i]+":</b> "+B.dos[h][i][1]+"</p>"]);
return o.map(function(x){return "<h3>"+x[0]+"</h3>"+x[1]}).join("")};
"""


# ---------------------------------------------------------------- sign-up form
# A plain form that posts to the Brevo sign-up form set in site.json (horoscope_email.form_url). Addresses go straight
# to Brevo and are never stored in this repository. Without a form_url the form is left out everywhere.

FORM = {
    "hi": {"h": "अपनी राशि का राशिफल रोज़ सुबह ईमेल पर पाएं", "p": "मुफ़्त है। जब चाहें, हर ईमेल के नीचे दिए लिंक से बंद कर सकते हैं।", "sign": "आपकी राशि", "pick": "राशि चुनें",
           "mail": "आपका ईमेल", "lang": "भाषा", "go": "रोज़ का राशिफल पाएं",
           "ok": 'मेरी उम्र 18 साल या ज़्यादा है। मुझे रोज़ का राशिफल ईमेल पर चाहिए, और इसके लिए Newswalas मेरा ईमेल और राशि रख सकता है। <a href="/privacy.html">गोपनीयता नीति</a>',
           "next": "इसके बाद आपको एक ईमेल मिलेगा। उसमें दिए बटन को दबाने पर ही राशिफल शुरू होगा।"},
    "en": {"h": "Get your sign's horoscope by email every morning", "p": "It is free. Stop any time with the link at the bottom of each email.", "sign": "Your sign", "pick": "Choose your sign",
           "mail": "Your email", "lang": "Language", "go": "Send me my daily horoscope",
           "ok": 'I am 18 or older. I want the daily horoscope by email, and Newswalas may keep my email address and sign for this. <a href="/privacy.html">Privacy policy</a>',
           "next": "You will get an email next. The horoscope starts only after you press the button in it."},
}


def form(cfg, lang, sign=""):
    url = ((cfg.get("horoscope_email") or {}).get("form_url") or "").strip()
    if not url.startswith("https://"):
        return ""
    f = FORM[lang]
    name = (lambda s: f"{s[2]} ({s[3]})") if lang == "hi" else (lambda s: f"{s[1]} ({s[3]})")
    opts = "".join(f'<option value="{s[0]}"{" selected" if s[0] == sign else ""}>{esc(name(s))}</option>' for s in astro.SIGNS)
    langs = "".join(f'<option value="{k}"{" selected" if k == lang else ""}>{v}</option>' for k, v in (("hi", "हिन्दी"), ("en", "English")))
    return (f'<form class="hsub" id="subscribe-{lang}" method="post" action="{esc(url)}" lang="{lang}"><h2>{f["h"]}</h2><p>{f["p"]}</p><div class="hf">'
            f'<label>{f["sign"]}<select name="RASHI" required><option value="">{f["pick"]}</option>{opts}</select></label>'
            f'<label>{f["mail"]}<input type="email" name="EMAIL" required autocomplete="email" maxlength="200" placeholder="name@example.com"></label>'
            f'<label>{f["lang"]}<select name="LANG">{langs}</select></label></div>'
            f'<label class="hok"><input type="checkbox" required><span>{f["ok"]}</span></label>'
            '<input type="text" name="email_address_check" value="" tabindex="-1" autocomplete="off" aria-hidden="true" class="hp">'
            f'<input type="hidden" name="locale" value="en"><input type="hidden" name="html_type" value="simple">'
            f'<button type="submit">{f["go"]}</button><p class="hn">{f["next"]}</p></form>')


CSS = (".hsub{background:var(--card);border:1px solid var(--rule);border-radius:10px;padding:20px;margin:26px 0}.hsub h2{border:0;padding:0;margin:0 0 4px;font-size:21px;line-height:1.4}"
       ".hsub p{margin:0 0 14px;font-size:15px;color:var(--mute)}.hf{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}.hsub label{display:block;font-size:14px;font-weight:600}"
       ".hsub select,.hsub input[type=email]{display:block;width:100%;box-sizing:border-box;margin-top:4px;min-height:46px;padding:8px 12px;font:inherit;font-size:16px;font-weight:400;border:1px solid var(--mute);border-radius:8px;background:var(--bg);color:var(--ink)}"
       ".hsub .hok{display:flex;gap:10px;align-items:flex-start;font-weight:400;margin:14px 0}.hok input{width:20px;height:20px;flex:none;margin:2px 0 0}.hsub .hp{position:absolute;left:-9999px}"
       ".hsub button{font:inherit;font-weight:700;min-height:46px;padding:8px 22px;border:0;border-radius:999px;background:var(--org);color:#091b44;cursor:pointer}.hsub .hn{margin:12px 0 0;font-size:13px}"
       ".hmsg{background:var(--card);border-left:4px solid var(--org);padding:12px 16px;border-radius:6px;font-weight:600}"
       ".hfacts{display:flex;flex-wrap:wrap;gap:8px;list-style:none;margin:14px 0;padding:0}.hfacts li{background:var(--card);border:1px solid var(--rule);border-radius:999px;padding:5px 14px;font-size:14px}"
       ".hdet h3{font-size:19px;line-height:1.45;margin:24px 0 4px}.hdet p,.hdet li,.hsub .hdet p{font-size:17px;line-height:1.75;margin:0 0 8px;color:var(--ink)}.hdet ul{margin:0;padding-left:20px}"
       ".htext{font-size:19px;line-height:1.75}.hsign{font-size:42px;line-height:1;color:var(--saf)}")

NOTE = {"hi": "राशिफल चंद्र राशि और उस दिन चंद्रमा की स्थिति (गोचर) के हिसाब से लिखा जाता है, और इसे लिखने में एआई की मदद ली जाती है। यह आस्था और मनोरंजन के लिए है। सेहत, पैसे या क़ानूनी मामलों के फ़ैसले इसके भरोसे न लें।",
        "en": "Horoscopes are written for the Moon sign, from the Moon's position that day, with help from AI. They are for faith and entertainment. Do not base health, money or legal decisions on them."}


def facts(x, lang):
    i = 0 if lang == "hi" else 1
    lab = ("शुभ रंग", "शुभ अंक") if lang == "hi" else ("Lucky colour", "Lucky number")
    return [x["mood"][i], f"{lab[0]}: {x['colour'][i]}", f"{lab[1]}: {x['n']}"]


def date_text(date, lang):
    return sitegen.hi_date(date.isoformat()) if lang == "hi" else f"{date.day} {date:%B %Y}"


def sign_page(k, date, day, cfg):
    """The plain page at /astrology/<sign>: Hindi, then English. Its script shows the reader's own today if the page is older."""
    s, x = SIGN[k], day["s"][k]
    url = f"{cfg['base_url']}astrology/{k}"
    title = f"{s[2]} राशिफल आज का ({s[1]} horoscope today)"
    desc = f"{date_text(date, 'hi')} का {s[2]} राशिफल: {x['t'][0]}"[:200]

    def part(lang):
        i = 0 if lang == "hi" else 1
        li = "".join(f"<li>{esc(v)}</li>" for v in facts(x, lang))
        return (f'<p class="meta" data-hd="{lang}">{date_text(date, lang)}</p><p class="htext" data-ht="{lang}">{esc(x["t"][i])}</p>'
                f'<ul class="hfacts" data-hf="{lang}">{li}</ul><div class="hdet" data-hl="{lang}">{detail(k, day, lang)}</div>')
    others = "".join(f'<a href="{o[0]}">{o[4]}&#xFE0E; {o[2]}</a>' for o in astro.SIGNS if o[0] != k)
    inner = (f'<article><p class="langs" style="margin:18px 0 0"><a href="./">राशिफल</a></p><h1><span class="hsign" aria-hidden="true">{s[4]}&#xFE0E;</span> {s[2]} राशिफल</h1>{part("hi")}'
             f'<p class="meta">नाम के अक्षर: {s[5]}</p>{sitegen.share_bar(s[2] + " राशिफल आज का", url)}{form(cfg, "hi", k)}'
             f'<div lang="en"><h2>{s[1]} ({s[3]}) horoscope</h2>{part("en")}<p class="meta">Name letters: {s[6]}</p></div>'
             f'<h2>बाक़ी राशियां</h2><p class="langs">{others}</p><p class="cap">{NOTE["hi"]}</p><p class="cap" lang="en">{NOTE["en"]}</p></article>')
    fresh = ("<script src=\"/horoscope.js\"></script><script>(function(){var H=window.HORO,d=new Date(Date.now()+198e5).toISOString().slice(0,10),D=H&&H.days[d];"
             f"if(!D||d==='{date.isoformat()}')return;var x=D.s['{k}'],q=function(a,l){{return document.querySelector('['+a+'='+l+']')}};"
             "['hi','en'].forEach(function(l,i){q('data-ht',l).textContent=x.t[i];"
             f"q('data-hl',l).innerHTML=H.detail('{k}',d,i);"
             "q('data-hd',l).textContent=new Date(d+'T12:00:00+05:30').toLocaleDateString(l+'-IN',{day:'numeric',month:'long',year:'numeric',timeZone:'Asia/Kolkata'});"
             "var f=q('data-hf',l).children;f[0].textContent=x.mood[i];f[1].textContent=(i?'Lucky colour: ':'शुभ रंग: ')+x.colour[i];f[2].textContent=(i?'Lucky number: ':'शुभ अंक: ')+x.n})})()</script>")
    head = (f'<meta property="og:type" content="article"><meta property="og:site_name" content="Newswalas"><meta property="og:title" content="{esc(title)}">'
            f'<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{esc(url)}"><meta property="og:image" content="{cfg["base_url"]}brand/og-default.jpg">'
            f'<style>{sitegen.SHARE_CSS}{CSS}</style>{sitegen.share_js(k, "astrology", "", False)}')
    return sitegen.shell(title, desc, url, "hi", inner + fresh, head, depth=1)


def build(cfg):
    """site/horoscope.js (yesterday to four days ahead) and the 12 sign pages. Returns the pages' addresses for the sitemap."""
    now, days = today(), written()
    span = {}
    for n in range(-1, 5):
        d = now + dt.timedelta(days=n)
        span[d.isoformat()] = for_day(d, days)
    out = {"signs": [list(s) for s in astro.SIGNS], "note": NOTE, "form": {lang: form(cfg, lang) for lang in ("hi", "en")}, "days": span,
           "bank": {"order": ORDER, "sections": B.SECTIONS, "planets": B.PLANETS, "theme": B.THEME, "tone": B.TONE, "dos": B.DOS, "heads": HEADS, "ord": [ORD_HI, ORD_EN]}}
    open(os.path.join(SITE, "horoscope.js"), "w", encoding="utf-8").write(
        f"/* Generated by pipeline/horoscope.py */\nwindow.HORO={json.dumps(out, ensure_ascii=False)};\n{DETAIL_JS}")
    os.makedirs(os.path.join(SITE, "astrology"), exist_ok=True)
    for k in astro.KEYS:
        open(os.path.join(SITE, "astrology", k + ".html"), "w", encoding="utf-8").write(sign_page(k, now, span[now.isoformat()], cfg))
    return [(f"{cfg['base_url']}astrology/{k}", now.isoformat()) for k in astro.KEYS]


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    bad = problems(json.load(open(sys.argv[2], encoding="utf-8")))
    print("\n".join(bad) or "OK")
    sys.exit(1 if bad else 0)

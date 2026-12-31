"""Extra files for the static site, rebuilt on every publish.

Reads site.json (repo root) and writes into site/:
  config.js      window.SITE: contact details and ad settings for index.html
  every .html    the Google Analytics and AdSense tags, from site.json (old story pages included)
  ads.txt        authorised ad sellers (AdSense line plus any extra lines)
  robots.txt     lets crawlers in and points them to the sitemap
  sitemap.xml    home page, policy pages and one page per story
  <category>/<id>.html
                 a plain, crawlable page per story (Hindi first) for search
                 engines, ad reviewers and link previews; readers who switch
                 language go on to the main site. The category is the story's
                 state (uttar-pradesh/...), or else national, business, sports...
  <category>/index.html
                 the main site opened on that category, copied from index.html
  news/<id>.html only for stories published before categories were added to
                 addresses (Dec 2026): sends the old link to the new address
"""
import datetime as dt
import glob
import html
import hashlib
import json
import os
import re

from states import BY_KEY, HI_NAME, STATES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")

DEFAULTS = {
    "base_url": "https://www.newswalas.com/",
    "publisher_name": "Newswalas",
    "contact_email": "",
    "contact_phone": "",
    "grievance_officer": {"name": "", "email": ""},
    "postal_address": "",
    "adsense": {"client": "", "slots": {}},
    "direct_ads": [],
    "ads_txt_extra": [],
    "google_analytics_id": "",
    "horoscope_email": {},
}
POLICY_PAGES = ["about", "editorial-standards", "corrections", "privacy", "terms", "contact", "advertise", "photo-credits"]


def settings():
    cfg = dict(DEFAULTS)
    path = os.path.join(ROOT, "site.json")
    if os.path.exists(path):
        cfg.update({k: v for k, v in json.load(open(path, encoding="utf-8")).items() if not k.startswith("_")})
    if not cfg["base_url"].endswith("/"):
        cfg["base_url"] += "/"
    client = (cfg.get("adsense") or {}).get("client", "").strip()
    if client and not client.startswith("ca-pub-"):
        client = "ca-" + client if client.startswith("pub-") else "ca-pub-" + client
    cfg["horoscope_email"] = {"form_url": "", "sender_name": "Newswalas राशिफल", "sender_email": "rashifal@newswalas.com",
                              **(cfg.get("horoscope_email") or {})}
    cfg["google_analytics_id"] = str(cfg.get("google_analytics_id") or "").strip()
    cfg["adsense"] = {"client": client, "slots": (cfg.get("adsense") or {}).get("slots", {})}
    return cfg


MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"]


def hi_date(d):
    d = dt.date.fromisoformat(d)
    return f"{d.day} {MONTHS_HI[d.month - 1]} {d.year}"


# ---------------------------------------------------------------- addresses
# Keep in step with catOf() and SECTIONS in site/index.html. The sections politics (default) and india share "national".
SECTION_CATS = {"national": ("National", "देश"), "politics": ("Politics", "राजनीति"), "world": ("World", "दुनिया"),
                "business": ("Business", "कारोबार"), "sports": ("Sports", "खेल"), "entertainment": ("Entertainment", "मनोरंजन"),
                "tech": ("Tech and science", "टेक और विज्ञान"), "health": ("Health", "सेहत"),
                "education": ("Education and jobs", "शिक्षा और नौकरी")}
OTHER_VIEWS = {"archive": ("Archive", "आर्काइव"), "states": ("All states", "सभी राज्य"), "astrology": ("Daily horoscope", "आज का राशिफल"),
               "reels": ("News reels", "ख़बर रील"), "festivals": ("Festivals and greeting posters", "त्योहार और पोस्टर")}


def category(s):
    """The first part of a story's address: its state, or else its section."""
    if s.get("st"):
        return s["st"]
    sec = s.get("sec") or "politics"
    return "national" if sec in ("politics", "india") else sec


def cat_names(cat):
    """(English, Hindi) name of a category."""
    return (BY_KEY[cat][1], HI_NAME[cat]) if cat in BY_KEY else SECTION_CATS[cat]


def story_path(s):
    """Address of a story below the site root. GitHub Pages serves <path>.html at <path>."""
    return f"{category(s)}/{s['id']}"


def page_exists(sid):
    """True if any story, in any category, has ever used this id."""
    return bool(glob.glob(os.path.join(SITE, "*", sid + ".html")))


def esc(s):
    return html.escape(str(s or ""), quote=True)


# ---------------------------------------------------------------- share buttons
# WhatsApp, Facebook, X and Telegram links, copy link, and the phone's own share sheet where the browser has one.
# Keep in step with shareBar() in site/index.html.
ICONS = {"wa": "M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z", "fb": "M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z", "x": "M14.234 10.162 22.977 0h-2.072l-7.591 8.824L7.251 0H.258l9.168 13.343L.258 24H2.33l8.016-9.318L16.749 24h6.993zm-2.837 3.299-.929-1.329L3.076 1.56h3.182l5.965 8.532.929 1.329 7.754 11.09h-3.182z", "tg": "M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z", "ln": "M10.59 13.41a1 1 0 0 0 1.41 0l4-4a3 3 0 0 0-4.24-4.24l-1.5 1.5a1 1 0 0 0 1.41 1.41l1.5-1.5a1 1 0 0 1 1.42 1.42l-4 4a1 1 0 0 0 0 1.41zm2.82-2.82a1 1 0 0 0-1.41 0l-4 4a3 3 0 0 0 4.24 4.24l1.5-1.5a1 1 0 0 0-1.41-1.41l-1.5 1.5a1 1 0 0 1-1.42-1.42l4-4a1 1 0 0 0 0-1.41z", "sh": "M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11A2.99 2.99 0 0 0 21 5a3 3 0 1 0-5.91.7L8.04 9.81A3 3 0 0 0 3 12a3 3 0 0 0 5.04 2.19l7.12 4.16c-.05.21-.08.43-.08.65A2.92 2.92 0 1 0 18 16.08z"}
SHARE_CSS = (
    ".share{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:14px 0}.share .sl{font-size:13px;color:var(--mute);font-weight:600}"
    ".share a,.share button{display:inline-flex;align-items:center;gap:7px;min-height:40px;padding:0 14px;border-radius:999px;border:1px solid var(--rule);"
    "background:var(--bg);color:var(--ink);font:600 14px/1 inherit;font-family:inherit;text-decoration:none;cursor:pointer}"
    ".share a:hover,.share button:hover{border-color:var(--ink)}.share svg{width:18px;height:18px;flex:none;fill:currentColor}"
    ".share .wa{background:#25D366;border-color:#25D366;color:#fff}.share .cp.ok{border-color:#25D366;color:#1a8f47}.share .fb svg{fill:#0866FF}.share .tg svg{fill:#26A5E4}"
    ".share .nat{display:none}.can-share .share .nat{display:inline-flex}"
    ".share-end{border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);padding:14px 0}.share-end b{width:100%}"
    "@media(max-width:560px){.share .lbl{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}"
    ".share a,.share button{width:44px;height:44px;padding:0;justify-content:center}.share{gap:8px}.share .sl{display:none}.can-share .share .tg{display:none}.share .wa,.share .cp.ok{width:auto;padding:0 14px}"
    ".share .wa .lbl,.share .cp.ok .lbl{position:static;width:auto;height:auto;clip:auto}}"
)


def _svg(k):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ICONS[k]}"/></svg>'


def share_bar(title, url, end=False):
    from urllib.parse import quote
    e = lambda x: quote(x, safe="")
    nets = [("wa", "WhatsApp", f"https://wa.me/?text={e(title + chr(10) + chr(10) + url)}"),
            ("fb", "Facebook", f"https://www.facebook.com/sharer/sharer.php?u={e(url)}"),
            ("x", "X", f"https://x.com/intent/tweet?text={e(title)}&url={e(url)}"),
            ("tg", "Telegram", f"https://t.me/share/url?url={e(url)}&text={e(title)}")]
    head = "<b>इस ख़बर को शेयर करें</b>" if end else '<span class="sl">शेयर करें:</span>'
    return (f'<div class="share{" share-end" if end else ""}" role="group" aria-label="इस ख़बर को शेयर करें" data-u="{esc(url)}" data-t="{esc(title)}">{head}'
            f'<button type="button" class="nat" data-share="native">{_svg("sh")}<span class="lbl">शेयर करें</span></button>'
            + "".join(f'<a class="{k}" href="{esc(u)}" target="_blank" rel="noopener" aria-label="{n}">{_svg(k)}<span class="lbl">{n}</span></a>' for k, n, u in nets)
            + f'<button type="button" class="cp" data-share="copy">{_svg("ln")}<span class="lbl">लिंक कॉपी करें</span></button></div>')


def share_js(sid, cat, st, in_app):
    """Copy and native share, and the handover to the main site, which shows the same story at the same address with the
    language switch. It happens when the link asks for a language (?l=en or ?l=reg, set by the main site's share links),
    when the reader has chosen English or the state's language before, and when they are already reading on the main site
    in this tab (so reloading keeps their view). ?p=1 always stays here. Search engines and link previews read this page
    as it is. Stories that have left the main site's data (in_app false) have no handover."""
    handover = ""
    if in_app:
        handover = ("var q=new URLSearchParams(location.search),l=q.get('l');"
                    "try{var s=localStorage;if(l==='en'){s.setItem('rn-lang','en');" + (f"s.removeItem('rn-reg-{st}')" if st else "") + "}"
                    + (f"if(l==='reg')s.setItem('rn-reg-{st}','1');" if st else "")
                    + "if(!q.has('p')&&(s.getItem('rn-lang')==='en'||sessionStorage.getItem('nw-app')"
                    + (f"||s.getItem('rn-reg-{st}')==='1'" if st else "")
                    + f")){{location.replace('/{cat}/?s={sid}');return}}}}catch(e){{}}")
    return ("<script>(function(){var d=document;if(navigator.share)d.documentElement.classList.add('can-share');"
            + handover +
            "d.addEventListener('click',function(e){var b=e.target.closest('[data-share]');if(!b)return;var r=b.closest('.share'),u=r.dataset.u,t=r.dataset.t;"
            "if(b.dataset.share==='native'){navigator.share({title:t,text:t,url:u}).catch(function(){});return}"
            "var s=b.querySelector('.lbl'),o=s.textContent,ok=function(){s.textContent='लिंक कॉपी हो गया';b.classList.add('ok');setTimeout(function(){s.textContent=o;b.classList.remove('ok')},2000)};"
            "(navigator.clipboard?navigator.clipboard.writeText(u):Promise.reject()).then(ok,function(){var i=d.createElement('textarea');i.value=u;d.body.appendChild(i);i.select();try{d.execCommand('copy');ok()}catch(x){}i.remove()})});"
            "})()</script>")


# Google ad units on story pages. Like the ad() units in site/index.html, they take no space until Google fills them.
AD_CSS = (".ad{text-align:center;margin:0 auto}.ad .adl{display:none;font-size:11px;letter-spacing:.08em;color:var(--mute);margin-bottom:4px}"
          ".ad:has(ins[data-ad-status=filled]){margin:26px auto}.ad:has(ins[data-ad-status=filled]) .adl{display:block}"
          "ins.adsbygoogle[data-ad-status=unfilled]{display:none!important}")


def ad_unit(cfg, pos):
    client, slot = cfg["adsense"]["client"], str(cfg["adsense"]["slots"].get(pos) or "").strip()
    if not client or not slot:
        return ""
    return (f'<aside class="ad" aria-label="विज्ञापन"><span class="adl">विज्ञापन</span><ins class="adsbygoogle" style="display:block" data-ad-client="{esc(client)}" '
            f'data-ad-slot="{esc(slot)}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
            "<script>(adsbygoogle=window.adsbygoogle||[]).push({})</script></aside>")


def story_page(s, cfg, photo, in_app=True):
    hi = s.get("hi") or {}
    h, d, body, lang = (hi.get("h"), hi.get("d"), hi.get("b"), "hi") if hi.get("h") else (s["h"], s["d"], s["b"], "en")
    base = cfg["base_url"]
    cat = category(s)
    cat_en, cat_hi = cat_names(cat)
    url = base + story_path(s)
    img = f"{base}img/{s['id']}.jpg" if photo else ""
    pub = s["ts"]
    arc = s.get("ev")
    if arc:  # archive story: published when compiled, about an earlier event
        pub = f'{s["arc"]}T12:00:00+05:30'
    ld = {
        "@context": "https://schema.org", "@type": "NewsArticle", "headline": h[:110], "description": d,
        "datePublished": pub, "dateModified": pub, "inLanguage": lang, "mainEntityOfPage": url, "articleSection": cat_en,
        "author": {"@type": "Organization", "name": cfg["publisher_name"]},
        "publisher": {"@type": "Organization", "name": cfg["publisher_name"]},
    }
    if img:
        ld["image"] = [img]
    if arc:
        ld["temporalCoverage"] = arc
    other = "English" if lang == "hi" else "हिन्दी"
    cap = ""
    if photo:
        lic = f', <a href="{esc(photo[3])}" rel="noopener">{esc(photo[2])}</a>' if photo[2] else ""  # none on supplied photos
        cap = f'<p class="cap">{esc(photo[0])} Photo: {esc(photo[1])}{lic}.</p>'
    paras = "".join(f"<p>{esc(p)}</p>" + (ad_unit(cfg, "article") if i == 2 and len(body) > 4 else "") for i, p in enumerate(body))
    when = dt.datetime.fromisoformat(pub).strftime("%d.%m.%Y, %H:%M IST")
    meta, arclink = f"Newswalas डेस्क · {esc(when)}", ""
    if arc:
        meta = (f'<b>आर्काइव</b> · घटना की तारीख़: {esc(hi_date(arc))} · '
                f'{esc(hi_date(s["arc"]))} को सार्वजनिक रिकॉर्ड से तैयार की गई')
        arclink = '<a href="../archive.html">आर्काइव</a>'

    head = (f'<meta property="og:type" content="article"><meta property="og:site_name" content="Newswalas">'
            f'<meta property="og:title" content="{esc(h)}"><meta property="og:description" content="{esc(d)}"><meta property="og:url" content="{esc(url)}">'
            + f'<meta property="og:image" content="{esc(img or base + "brand/og-default.jpg")}"><meta name="twitter:card" content="summary_large_image">'
            + f'<meta property="article:published_time" content="{esc(pub)}">'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
            f'<style>{SHARE_CSS}{AD_CSS}</style>{share_js(esc(s["id"]), cat, s.get("st", ""), in_app)}')
    pic = f'<img src="../img/{esc(s["id"])}.jpg" alt="" width="1280" height="720">' if photo else ''
    more = f'<a href="./?s={esc(s["id"])}">{other} या अपनी भाषा में पढ़ें</a> ' if in_app else ""
    inner = (f'<article><p class="langs" style="margin:18px 0 0"><a href="./">{esc(cat_hi)}</a></p><h1>{esc(h)}</h1><p class="dek">{esc(d)}</p><p class="meta">{meta}</p>{HEAR}{share_bar(h, url)}{pic}{cap}{paras}{share_bar(h, url, True)}'
             f'<p class="langs">{more}{arclink}<a href="../">सभी ख़बरें</a></p></article>{ad_unit(cfg, "end")}')
    return shell(h, d, url, lang, inner, head, depth=1)


def moved_page(s, cfg, photo):
    """At an address a story used to have: sends readers and search engines to the new one. Link previews still work."""
    v = s["hi"] if (s.get("hi") or {}).get("h") else s
    url = cfg["base_url"] + story_path(s)
    img = cfg["base_url"] + (f"img/{s['id']}.jpg" if photo else "brand/og-default.jpg")
    return (f'<!DOCTYPE html>\n<html lang="{"hi" if v is not s else "en"}">\n<head>\n<meta charset="utf-8">\n<title>{esc(v["h"])} | Newswalas</title>\n'
            f'<link rel="canonical" href="{esc(url)}">\n<script>location.replace("/{esc(story_path(s))}"+location.search)</script>\n'
            f'<meta http-equiv="refresh" content="0; url={esc(url)}">\n'
            f'<meta property="og:type" content="article"><meta property="og:title" content="{esc(v["h"])}"><meta property="og:description" content="{esc(v["d"])}">'
            f'<meta property="og:url" content="{esc(url)}"><meta property="og:image" content="{esc(img)}"><meta name="twitter:card" content="summary_large_image">\n'
            f'</head>\n<body><p><a href="{esc(url)}">{esc(v["h"])}</a></p></body>\n</html>\n')


def pruned_stories():
    """Stories that have left the front page (data/archive/*.json). Their pages stay online."""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "archive", "*.json"))):
        out += json.load(open(f, encoding="utf-8"))
    return out


def write_stories(stories, photos, cfg, live_ids):
    """One page per story in its category's folder, and a redirect at every other address it has had."""
    by_id = {s["id"]: s for s in stories}
    for s in stories:
        path = os.path.join(SITE, story_path(s) + ".html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(story_page(s, cfg, photos.get(s["id"]), s["id"] in live_ids))
    # news/<id>.html from before categories, and stories whose state or section was corrected later
    for path in glob.glob(os.path.join(SITE, "*", "*.html")):
        cat, name = os.path.split(os.path.relpath(path, SITE))
        s = by_id.get(name[:-5])
        if s and cat != category(s):
            open(path, "w", encoding="utf-8").write(moved_page(s, cfg, photos.get(s["id"])))


def version_scripts():
    """index.html asks for listen.js and festivals.js by a hash of their contents, so browsers fetch them again only when they change."""
    path = os.path.join(SITE, "index.html")
    page = open(path, encoding="utf-8").read()
    for name in ("listen", "festivals"):
        tag = hashlib.md5(open(os.path.join(SITE, name + ".js"), "rb").read()).hexdigest()[:8]
        page, n = re.subn(rf'src="/{name}\.js\?v=[^"]*"', f'src="/{name}.js?v={tag}"', page)
        if n != 1:
            raise RuntimeError(f"index.html does not load {name}.js once")
    open(path, "w", encoding="utf-8").write(page)


def category_pages(cfg):
    """<category>/index.html and the folders in OTHER_VIEWS: index.html with that page's title and address, so that opening or
    reloading /uttar-pradesh/ works on a static host. Edit index.html, not these copies."""
    version_scripts()
    page = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    # Data files are versioned by the clock here, so these copies change only when index.html does, not on every publish.
    page = re.sub(r'<script src="/(config|news|today)\.js\?v=[^"]*"[^>]*></script>',
                  lambda m: f"""<script>document.write('<script src="/{m.group(1)}.js?v='+Math.floor(Date.now()/3e5)+'"><\\/script>')</script>""", page)
    page = re.sub(r"archive\.js\?v=[0-9]*", "archive.js?v=", page)
    names = {**{s[0]: cat_names(s[0]) for s in STATES}, **SECTION_CATS, **OTHER_VIEWS}
    for cat, (en, hi) in names.items():
        title = f"{hi} की ख़बरें" if cat not in OTHER_VIEWS else hi
        if cat == "astrology":
            title = "आज का राशिफल, सभी 12 राशियां"
        desc = f"{hi} की ताज़ा ख़बरें हिन्दी और अंग्रेज़ी में। {en} news on Newswalas." if cat not in OTHER_VIEWS else f"Newswalas: {hi}. {en}."
        if cat == "astrology":
            desc = "मेष से मीन तक सभी 12 राशियों का आज का राशिफल, हिन्दी और अंग्रेज़ी में। Today's horoscope for all 12 signs."
        if cat == "festivals":
            desc = "त्योहार और ख़ास दिनों का कैलेंडर। अपने नाम और फ़ोटो के साथ शुभकामना पोस्टर बनाएं और WhatsApp पर भेजें। Make a free greeting poster for any day."
        if cat == "reels":
            desc = "एक स्क्रीन पर एक ख़बर: दिन की बड़ी ख़बरें कार्ड में पढ़ें, सुनें और भेजें। The day's top stories as swipeable cards."
        url = f"{cfg['base_url']}{cat}/"
        out = page
        for pat, new in [(r"<title>.*?</title>", f"<title>{esc(title)} | Newswalas</title>"),
                         (r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{esc(desc)}">'),
                         (r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{esc(title)} | Newswalas">'),
                         (r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{esc(url)}"><meta property="og:url" content="{esc(url)}">')]:
            out, n = re.subn(pat, lambda m: new, out, count=1)
            if n != 1:
                raise RuntimeError(f"index.html has no {pat}")
        os.makedirs(os.path.join(SITE, cat), exist_ok=True)
        open(os.path.join(SITE, cat, "index.html"), "w", encoding="utf-8").write(out)


def build(stories, photos, now, arc_photos=None, arc_stories=()):
    cfg = settings()
    base = cfg["base_url"]
    public = {k: cfg[k] for k in ("base_url", "publisher_name", "contact_email", "grievance_officer", "postal_address", "adsense", "direct_ads")}

    lines = ["# Authorised digital sellers for Newswalas (IAB ads.txt). Generated from site.json."]
    if cfg["adsense"]["client"]:
        lines.append(f"google.com, {cfg['adsense']['client'].replace('ca-', '', 1)}, DIRECT, f08c47fec0942fa0")
    lines += [str(x) for x in cfg.get("ads_txt_extra", [])]
    open(os.path.join(SITE, "ads.txt"), "w").write("\n".join(lines) + "\n")

    open(os.path.join(SITE, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n")

    urls = [(base, now.date().isoformat())] + [(f"{base}{k}.html", "") for k in POLICY_PAGES]
    if arc_stories:
        urls.append((f"{base}archive.html", ""))
    urls += [(f"{base}{k}/", "") for k in [*SECTION_CATS, *BY_KEY, "reels", "festivals"]]
    # every story ever published keeps its page and stays listed, also after it leaves the front page
    live_ids = {s["id"] for s in [*stories, *arc_stories]}
    old = [s for s in pruned_stories() if s["id"] not in live_ids]
    old_photos = {s["id"]: s["ph"] for s in old if s.get("ph") and os.path.exists(os.path.join(SITE, "img", s["id"] + ".jpg"))}
    every = [*stories, *old, *arc_stories]
    write_stories(every, {**old_photos, **photos, **(arc_photos or {})}, cfg, live_ids)
    urls += sorted((base + story_path(s), s.get("ev") or s["ts"][:10]) for s in every)
    try:  # the horoscope must never hold up the news
        import horoscope
        urls += [(f"{base}astrology/", now.date().isoformat())] + horoscope.build(cfg)
    except Exception as e:
        print(f"::warning::horoscope pages not updated: {type(e).__name__}: {e}")
    try:
        import elections
        urls += elections.build(cfg, every)
        public["elections"] = elections.teaser()
    except Exception as e:
        print(f"::warning::elections pages not updated: {type(e).__name__}: {e}")
    try:
        import today
        today.build(cfg)
    except Exception as e:
        print(f"::warning::weather and panchang not updated: {type(e).__name__}: {e}")
    open(os.path.join(SITE, "config.js"), "w", encoding="utf-8").write(
        "/* Generated from site.json by pipeline/sitegen.py. Edit site.json, not this file. */\n"
        f"window.SITE={json.dumps(public, ensure_ascii=False)};\n")
    for k in POLICY_PAGES:
        open(os.path.join(SITE, k + ".html"), "w", encoding="utf-8").write(
            policy_page(k, cfg, list(stories) + list(arc_stories), {**photos, **(arc_photos or {})}))
    body = "".join(f"<url><loc>{esc(u)}</loc>{f'<lastmod>{m}</lastmod>' if m else ''}</url>" for u, m in urls)
    open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8").write(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n')
    apply_head_tags(cfg)
    return cfg


# ---------------------------------------------------------------- Google Analytics and AdSense
# One pass over every page in site/, so the homepage, archive, policy pages and every story page ever written
# carry the same tags. Each tag sits between its own markers right after <head>; changing or clearing
# google_analytics_id or adsense.client in site.json updates or removes it everywhere on the next publish.

GA_START, GA_END = "<!-- google-analytics -->", "<!-- /google-analytics -->"
ADS_START, ADS_END = "<!-- google-adsense -->", "<!-- /google-adsense -->"
HEAD_TAGS_RE = re.compile("|".join(re.escape(a) + r".*?" + re.escape(b) + r"\n?"
                                   for a, b in [(GA_START, GA_END), (ADS_START, ADS_END)]), re.S)


def analytics_tag(ga_id):
    if not re.fullmatch(r"G-[A-Z0-9]+", ga_id or ""):
        return ""
    return (f'{GA_START}\n<script async src="https://www.googletagmanager.com/gtag/js?id={ga_id}"></script>\n'
            "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
            f"gtag('js',new Date());gtag('config','{ga_id}');</script>\n{GA_END}\n")


def adsense_tag(client):
    if not re.fullmatch(r"ca-pub-\d+", client or ""):
        return ""
    return (f'{ADS_START}\n<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={client}"\n'
            f'     crossorigin="anonymous"></script>\n{ADS_END}\n')


def apply_head_tags(cfg):
    tag = analytics_tag(cfg.get("google_analytics_id", "")) + adsense_tag(cfg["adsense"]["client"])
    for path in glob.glob(os.path.join(SITE, "*.html")) + glob.glob(os.path.join(SITE, "*", "*.html")) + glob.glob(os.path.join(SITE, "elections", "*", "*.html")):
        old = open(path, encoding="utf-8").read()
        if '<meta http-equiv="refresh"' in old:  # a redirect: the visit is counted at the new address
            continue
        new = HEAD_TAGS_RE.sub("", old)
        if tag:
            new = new.replace("<head>\n", "<head>\n" + tag, 1) if "<head>\n" in new else new.replace("<head>", "<head>\n" + tag, 1)
        if new != old:
            open(path, "w", encoding="utf-8").write(new)


# ---------------------------------------------------------------- policy pages
# Each page is bilingual: Hindi first, then English. {email}, {go} etc. are filled from site.json.

POLICY = {
"about": ("हमारे बारे में", "About us", """
<p>Newswalas पर आपको रोज़ की हर ज़रूरी ख़बर एक जगह मिलती है: राजनीति, देश-दुनिया, कारोबार, खेल, मनोरंजन, टेक, सेहत और पढ़ाई-नौकरी, दिल्ली से लेकर हर राज्य और केंद्रशासित प्रदेश तक। साइट की मुख्य भाषा हिन्दी है। हर ख़बर अंग्रेज़ी में भी पढ़ी जा सकती है, और राज्यों की ख़बरें उस राज्य की अपनी भाषा में भी।</p>
<p>हमारी ख़बरें सार्वजनिक स्रोतों की जानकारी के आधार पर अपने शब्दों में लिखी जाती हैं। हम कैसे काम करते हैं, यह <a href="editorial-standards.html">संपादकीय मानक</a> में लिखा है।</p>
<p>प्रकाशक: {publisher}। {contact_line}</p>
""", """
<p>Newswalas is an Indian daily news portal: politics, India and the world, business, sports, entertainment, tech, health, and education and jobs, from Delhi to every state and union territory. The site's main language is Hindi. Every story can also be read in English, and state stories in that state's own language.</p>
<p>Our stories are written fresh from facts in public sources. How we work is set out in our <a href="editorial-standards.html">editorial standards</a>.</p>
<p>Publisher: {publisher}. {contact_line_en}</p>
"""),
"editorial-standards": ("संपादकीय मानक", "Editorial standards", """
<p><b>स्रोत।</b> हर ख़बर सार्वजनिक स्रोतों में मौजूद जानकारी के आधार पर अपने शब्दों में लिखी जाती है: सरकारी प्रेस रिलीज़ (पीआईबी, आकाशवाणी, चुनाव आयोग, राज्य सरकारें), संसद, विधानसभाओं और अदालतों के रिकॉर्ड, कंपनियों, खेल संस्थाओं और इसरो जैसी एजेंसियों की आधिकारिक जानकारी, और खुले तौर पर छपी रिपोर्टें। पीटीआई या एएनआई जैसी पैसे लेकर ख़बर देने वाली एजेंसियों की ख़बरें हम कभी कॉपी नहीं करते।</p>
<p><b>तकनीक का उपयोग।</b> ख़बरें लिखने, उनका सार बनाने और दूसरी भाषाओं में लिखने में एआई की मदद ली जाती है। छापने से पहले तथ्यों को स्रोतों से मिलाया जाता है, और नाम व आंकड़े सभी भाषाओं में एक जैसे रखे जाते हैं।</p>
<p><b>निष्पक्षता।</b> हम किसी दल या सरकार के पक्ष में नहीं लिखते। आरोपों के साथ, जहां उपलब्ध हो, दूसरे पक्ष का जवाब भी देते हैं। हम भारतीय प्रेस परिषद के पत्रकारिता आचरण के मानदंडों का पालन करते हैं।</p>
<p><b>विज्ञापन और ख़बरें अलग।</b> विज्ञापन हमेशा "विज्ञापन" लिखकर दिखाए जाते हैं। विज्ञापनदाता, सरकारी विज्ञापन देने वाले विभाग भी, हमारी ख़बरों के चयन या लेखन को प्रभावित नहीं करते।</p>
<p><b>तस्वीरें।</b> तस्वीरें खुले लाइसेंस वाली होती हैं और हर तस्वीर के साथ श्रेय दिया जाता है। पुरानी तस्वीरों को "फ़ाइल फ़ोटो" लिखा जाता है।</p>
<p><b>सुधार।</b> ग़लती बताने और शिकायत करने का तरीका <a href="corrections.html">सुधार और शिकायत</a> पेज पर है।</p>
""", """
<p><b>Sources.</b> Every story is written fresh from facts in public sources: government releases (PIB, AIR News, the Election Commission, state governments), legislative and court records, and openly available reporting. We never copy wire text from paid agencies such as PTI or ANI.</p>
<p><b>Use of technology.</b> We use AI to help write, summarise and translate stories. Facts are checked against the sources before publication, and names and figures are kept the same in every language.</p>
<p><b>Fairness.</b> We do not write for any party or government. Where a story carries an allegation, we include the other side's response where one is available. We follow the Press Council of India's Norms of Journalistic Conduct.</p>
<p><b>Ads are kept apart from news.</b> Advertisements are always labelled "Advertisement". Advertisers, including government departments that place ads, have no say in what we cover or how.</p>
<p><b>Photographs.</b> Photographs are openly licensed and credited. Older pictures are marked as file photos.</p>
<p><b>Corrections.</b> How to report a mistake or make a complaint is set out on our <a href="corrections.html">corrections and grievances</a> page.</p>
"""),
"corrections": ("सुधार और शिकायत", "Corrections and grievances", """
<p>अगर आपको किसी ख़बर में कोई ग़लती दिखे, तो ख़बर का लिंक और ग़लती का विवरण {email_or_soon} पर भेजें। पुष्टि होने पर हम ख़बर सुधारते हैं और उसके नीचे सुधार का नोट जोड़ते हैं।</p>
<p><b>शिकायत निवारण अधिकारी।</b> सूचना प्रौद्योगिकी (मध्यवर्ती दिशानिर्देश और डिजिटल मीडिया आचार संहिता) नियम, 2021 के तहत: {go}। हम शिकायत मिलने के 24 घंटे के भीतर उसकी पावती देते हैं और 15 दिनों के भीतर उस पर निर्णय लेते हैं।</p>
""", """
<p>If you see a mistake in a story, send the story's link and a description of the error to {email_or_soon_en}. Once confirmed, we correct the story and add a correction note beneath it.</p>
<p><b>Grievance officer.</b> Under the Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021: {go_en}. We acknowledge a grievance within 24 hours and decide on it within 15 days.</p>
"""),
"privacy": ("गोपनीयता नीति", "Privacy policy", """
<p>Newswalas पढ़ने के लिए खाता बनाने की ज़रूरत नहीं है, और हम आपसे नाम{or_mail_hi} नहीं मांगते।{except_hi}</p>
{subs_hi}{poll_hi}
<p><b>आपके ब्राउज़र में।</b> आपकी चुनी हुई भाषा, राज्य और शहर, और कुकी सूचना पर आपकी पसंद आपके अपने ब्राउज़र (localStorage) में रहती है। यह जानकारी हमारे पास नहीं आती।</p>
<p><b>होस्टिंग और फ़ॉन्ट।</b> साइट GitHub Pages पर होस्ट है, जो सुरक्षा के लिए आपका आईपी पता लॉग कर सकता है। अक्षर Google Fonts से लोड होते हैं।</p>
<p><b>विज्ञापन और कुकी।</b> हम Google AdSense समेत तीसरे पक्ष के विज्ञापन दिखा सकते हैं। Google जैसे तीसरे पक्ष के विक्रेता इस और दूसरी वेबसाइटों पर आपकी पिछली विज़िट के आधार पर विज्ञापन दिखाने के लिए कुकी का उपयोग करते हैं। Google की विज्ञापन कुकी उसे और उसके भागीदारों को आपकी विज़िट के आधार पर विज्ञापन दिखाने देती हैं। आप <a href="https://adssettings.google.com" rel="noopener">Google विज्ञापन सेटिंग</a> में वैयक्तिकृत विज्ञापन बंद कर सकते हैं, या <a href="https://www.aboutads.info" rel="noopener">www.aboutads.info</a> पर दूसरे विक्रेताओं की कुकी से बाहर निकल सकते हैं। Google डेटा का उपयोग कैसे करता है, यह <a href="https://policies.google.com/technologies/partner-sites" rel="noopener">यहां</a> पढ़ें।</p>
{analytics_hi}<p><b>सरकारी और सीधे विज्ञापन</b> हमारी अपनी साइट से तस्वीर के रूप में दिखते हैं और कोई कुकी नहीं रखते।</p>
<p><b>आपके अधिकार।</b> डिजिटल व्यक्तिगत डेटा संरक्षण अधिनियम, 2023 के तहत आप अपने बारे में रखे गए डेटा की जानकारी मांग सकते हैं, उसे सुधारने या मिटाने को कह सकते हैं। इसके लिए {email_or_soon} पर लिखें। शिकायत अधिकारी: {go}।</p>
<p>इस नीति में बदलाव होने पर यह पेज अपडेट किया जाएगा।</p>
""", """
<p>You do not need an account to read Newswalas, and we do not ask for your {name_mail_en}.{except_en}</p>
{subs_en}{poll_en}
<p><b>In your browser.</b> The language, state and city you choose and your cookie-notice choice are kept in your own browser (localStorage). This information does not reach us.</p>
<p><b>Hosting and fonts.</b> The site is hosted on GitHub Pages, which may log your IP address for security. Fonts load from Google Fonts.</p>
<p><b>Advertising and cookies.</b> We may show third-party ads, including Google AdSense. Third-party vendors, including Google, use cookies to serve ads based on your prior visits to this and other websites. Google's use of advertising cookies enables it and its partners to serve ads based on your visits to this and other sites. You can opt out of personalised advertising in <a href="https://adssettings.google.com" rel="noopener">Google Ads Settings</a>, or opt out of other vendors' cookies at <a href="https://www.aboutads.info" rel="noopener">www.aboutads.info</a>. See <a href="https://policies.google.com/technologies/partner-sites" rel="noopener">how Google uses data when you use partners' sites</a>.</p>
{analytics_en}<p><b>Government and direct ads</b> are shown as images from our own site and set no cookies.</p>
<p><b>Your rights.</b> Under the Digital Personal Data Protection Act, 2023, you can ask what data we hold about you and ask us to correct or erase it. Write to {email_or_soon_en}. Grievance officer: {go_en}.</p>
<p>If this policy changes, this page will be updated.</p>
"""),
"terms": ("उपयोग की शर्तें", "Terms of use", """
<p>इस साइट के लेख Newswalas के हैं। आप किसी ख़बर का लिंक और छोटा अंश श्रेय के साथ साझा कर सकते हैं, लेकिन पूरा लेख बिना अनुमति दोबारा प्रकाशित नहीं कर सकते।</p>
<p>तस्वीरें अपने-अपने स्वामियों की हैं और उनके साथ लिखे लाइसेंस के तहत इस्तेमाल की गई हैं। उन्हें दोबारा इस्तेमाल करने के लिए वही लाइसेंस देखें।</p>
<p>हम सटीक रहने की पूरी कोशिश करते हैं, लेकिन साइट की जानकारी "जैसी है" के आधार पर दी जाती है। बाहरी साइटों के लिंक सुविधा के लिए हैं; उनकी सामग्री के लिए हम ज़िम्मेदार नहीं हैं। विज्ञापनों में किए गए दावे विज्ञापनदाताओं के हैं।</p>
<p>ये शर्तें भारत के क़ानून के अधीन हैं।</p>
""", """
<p>Articles on this site belong to Newswalas. You may share a link and a short excerpt with credit, but may not republish a full article without permission.</p>
<p>Photographs belong to their owners and are used under the licence shown with each. To reuse one, follow that licence.</p>
<p>We work hard to be accurate, but the site's information is provided "as is". Links to other sites are for convenience; we are not responsible for their content. Claims made in advertisements are the advertisers' own.</p>
<p>These terms are governed by the laws of India.</p>
"""),
"contact": ("संपर्क", "Contact", """
<p>ख़बरों, सुधार, विज्ञापन या किसी और बात के लिए: {email_or_soon}।</p>
{phone_hi}
<p>शिकायत निवारण अधिकारी: {go}।</p>
{address_hi}
""", """
<p>For news tips, corrections, advertising or anything else: {email_or_soon_en}.</p>
{phone_en}
<p>Grievance officer: {go_en}.</p>
{address_en}
"""),
"advertise": ("विज्ञापन दें", "Advertise with us", """
<p>Newswalas पर विज्ञापन होम पेज, राज्य पेजों और ख़बरों के भीतर दिखते हैं, हिन्दी, अंग्रेज़ी और राज्य-भाषा के पाठकों के लिए। हर विज्ञापन पर "विज्ञापन" लिखा होता है।</p>
<p><b>सरकारी विज्ञापन।</b> हम केंद्रीय संचार ब्यूरो (CBC) और राज्य सूचना एवं जनसंपर्क विभागों के अभियान रिलीज़ ऑर्डर के आधार पर प्रकाशित करते हैं, और प्रकाशन का प्रमाण (स्क्रीनशॉट और इंप्रेशन) देते हैं।</p>
<p><b>राजनीतिक विज्ञापन</b> तभी स्वीकार होते हैं जब उन पर विज्ञापनदाता का नाम हो और, जहां चुनाव आयोग के नियमों में ज़रूरी हो, मीडिया प्रमाणन एवं निगरानी समिति (MCMC) का पूर्व-प्रमाणन हो।</p>
<p>हम भ्रामक, अवैध या नफ़रत फैलाने वाले विज्ञापन स्वीकार नहीं करते। विज्ञापन हमारी ख़बरों को प्रभावित नहीं करते।</p>
<p>संपर्क: {email_or_soon}।</p>
""", """
<p>Ads on Newswalas appear on the home page, state pages and within stories, for readers in Hindi, English and state languages. Every ad is labelled "Advertisement".</p>
<p><b>Government advertising.</b> We publish campaigns from the Central Bureau of Communication (CBC) and state information and public relations departments against a release order, and provide proof of publication (screenshots and impressions).</p>
<p><b>Political advertising</b> is accepted only when it names the advertiser and, where Election Commission rules require it, carries pre-certification from the Media Certification and Monitoring Committee (MCMC).</p>
<p>We do not accept misleading, unlawful or hateful ads. Ads have no influence on our coverage.</p>
<p>Contact: {email_or_soon_en}.</p>
"""),
}


def _fill(cfg):
    email = (cfg.get("contact_email") or "").strip()
    go = cfg.get("grievance_officer") or {}
    addr = (cfg.get("postal_address") or "").strip()
    phone = str(cfg.get("contact_phone") or "").strip()
    tel = f'<a href="tel:{esc(re.sub(r"[^+0-9]", "", phone))}">{esc(phone)}</a>' if phone else ""
    mail = f'<a href="mailto:{esc(email)}">{esc(email)}</a>' if email else ""
    go_mail = (go.get("email") or email or "").strip()
    go_line = ", ".join(x for x in [esc(go.get("name", "")), f'<a href="mailto:{esc(go_mail)}">{esc(go_mail)}</a>' if go_mail else ""] if x)
    poll = False
    try:
        poll = bool(json.load(open(os.path.join(ROOT, "data", "elections", "elections.json"), encoding="utf-8")).get("poll_api"))
    except (OSError, ValueError):
        pass
    subs = bool((cfg.get("horoscope_email") or {}).get("form_url"))
    return {
        "or_mail_hi": " या फ़ोन नंबर" if subs else ", फ़ोन नंबर या ईमेल",
        "name_mail_en": "name or phone number" if subs else "name, phone number or email",
        "except_hi": " ईमेल सिर्फ़ तब मांगते हैं जब आप रोज़ का राशिफल ईमेल पर पाना चाहें।" if subs else "",
        "except_en": " We ask for your email address only if you want the daily horoscope by email." if subs else "",
        "subs_hi": ("<p><b>राशिफल ईमेल।</b> अगर आप रोज़ का राशिफल मांगते हैं, तो हम आपका ईमेल पता, राशि और भाषा रखते हैं, और इनका इस्तेमाल सिर्फ़ यही ईमेल भेजने के लिए करते हैं। "
                    "यह जानकारी हमारी ईमेल सेवा Brevo के पास रहती है, जो यह भी गिनती है कि ईमेल खोला गया या नहीं। हम इसे किसी को बेचते नहीं हैं। "
                    "हर ईमेल के नीचे उसे बंद करने का लिंक होता है। यह सेवा 18 साल या उससे ज़्यादा उम्र के लोगों के लिए है।</p>\n") if subs else "",
        "poll_hi": ("<p><b>चुनाव पर आपकी राय।</b> किसी सीट पर वोट देने पर हम आपकी पसंद, ब्राउज़र का बनाया एक रैंडम नंबर और IP पते का ऐसा कोड रखते हैं जिससे असली पता नहीं निकाला जा सकता और जो हर दिन बदलता है। "
                    "इससे एक फ़ोन से एक ही वोट गिना जाता है। हम नाम या फ़ोन नंबर नहीं लेते।</p>\n") if poll else "",
        "poll_en": ("<p><b>Reader votes on elections.</b> When you vote on a seat we store your choice, a random number made by your browser and a one-way code made from your IP address that changes every day. "
                    "This lets us count one vote per phone. We do not take your name or number.</p>\n") if poll else "",
        "subs_en": ("<p><b>Horoscope emails.</b> If you ask for the daily horoscope, we keep your email address, sign and language, and use them only to send it. "
                    "They are held by our email service, Brevo, which also counts whether an email was opened. We do not sell them. "
                    "Every email has a link to stop. This service is for people aged 18 or over.</p>\n") if subs else "",
        "publisher": esc(cfg["publisher_name"]),
        "analytics_hi": ('<p><b>विज़िटर गिनती।</b> हम Google Analytics से गिनते हैं कि कितने लोग साइट पढ़ते हैं और कौन-सी ख़बरें पढ़ी जाती हैं। '
                         'इसके लिए Google कुकी रखता है और आपके ब्राउज़र, डिवाइस और लगभग जगह की जानकारी लेता है। इससे हमें यह पता नहीं चलता कि आप कौन हैं। '
                         'आप <a href="https://tools.google.com/dlpage/gaoptout" rel="noopener">Google Analytics ऑप्ट-आउट ऐड-ऑन</a> से इसे बंद कर सकते हैं।</p>\n')
                        if analytics_tag(cfg.get("google_analytics_id", "")) else "",
        "analytics_en": ('<p><b>Visitor statistics.</b> We use Google Analytics to count how many people read the site and which stories they read. '
                         'Google sets cookies for this and collects your browser, device and approximate location. It does not tell us who you are. '
                         'You can turn it off with the <a href="https://tools.google.com/dlpage/gaoptout" rel="noopener">Google Analytics opt-out add-on</a>.</p>\n')
                        if analytics_tag(cfg.get("google_analytics_id", "")) else "",
        "email_or_soon": mail or "हमारे संपर्क ईमेल (जल्द यहां दिया जाएगा)",
        "email_or_soon_en": mail or "our contact email (to be listed here shortly)",
        "contact_line": f"संपर्क: {mail}" if mail else "",
        "contact_line_en": f"Contact: {mail}" if mail else "",
        "go": go_line or "विवरण जल्द यहां दिया जाएगा",
        "go_en": go_line or "details to be listed here shortly",
        "phone_hi": f"<p>फ़ोन: {tel}</p>" if tel else "",
        "phone_en": f"<p>Phone: {tel}</p>" if tel else "",
        "address_hi": f"<p>पता: {esc(addr)}</p>" if addr else "",
        "address_en": f"<p>Address: {esc(addr)}</p>" if addr else "",
    }


# The menu at the foot of the screen on phones. Keep in step with .bnav in site/index.html. Listen reads the page aloud (site/listen.js).
BNAV = """<nav class="bnav" aria-label="Menu"><a href="/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11 12 4l8 7v9h-5.5v-6h-5v6H4z"/></svg><span>होम</span></a><a href="/reels/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10v18H7zM3 7v10M21 7v10"/></svg><span>रील</span></a><button type="button" data-listen-page><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 14v-2a8 8 0 0 1 16 0v2M4 14h3.5v6H4zM20 14h-3.5v6H20z"/></svg><span>सुनें</span></button><a href="/states/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21zM12 12a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z"/></svg><span>राज्य</span></a><a href="/festivals/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v15H4zM4 10h16M8 3v4M16 3v4M9 15l2 2 4-4"/></svg><span>पोस्टर</span></a></nav>"""
BNAV_CSS = """.bnav{display:none}
@media(max-width:760px){.bnav{position:fixed;inset:auto 0 0;z-index:55;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));background:#091b44;border-top:3px solid #ffb52e;padding-bottom:env(safe-area-inset-bottom)}.bnav :is(a,button){display:grid;justify-items:center;align-content:center;gap:2px;height:60px;padding:0;border:0;background:none;color:#dbe1f0;font:600 13px/1.25 Mukta,"Noto Sans Devanagari",system-ui,sans-serif;text-decoration:none;cursor:pointer}.bnav svg{width:25px;height:25px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.bnav .on{color:#ffb52e}.bnav :focus-visible{outline:3px solid #fff;outline-offset:-4px}body{padding-bottom:calc(63px + env(safe-area-inset-bottom))}}
"""
HEAR = ('<p><button type="button" class="hear" data-listen-page><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9v6h4l5 4.5V4.5L7 9zM15 8.5a5 5 0 0 1 0 7M17.5 6a8.5 8.5 0 0 1 0 12"/></svg>'
        "यह ख़बर सुनें</button></p>")


def shell(title, desc, url, lang, inner, head="", depth=0):
    up = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | Newswalas</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<link href="https://fonts.googleapis.com/css2?family=Mukta:wght@400;600;800&display=swap" rel="stylesheet">
<link rel="icon" type="image/png" href="{up}brand/favicon-64.png"><meta name="theme-color" content="#091b44">
{head}
<style>
:root{{color-scheme:light dark;--navy:#091b44;--org:#fd5302;--bg:light-dark(#fbf5ea,#0b1122);--ink:light-dark(#24160c,#f4ecdf);--mute:light-dark(#665243,#b9ae9f);--rule:light-dark(#e6d9c3,#2c3350);--card:light-dark(#fff,#151d38);--saf:light-dark(#a83a12,#ff9a5e)}}
body{{margin:0;background:var(--bg);color:var(--ink);font:19px/1.7 Mukta,"Noto Sans Devanagari",system-ui,sans-serif}}
a{{color:inherit}}.w{{max-width:760px;margin:0 auto;padding:0 18px}}
header{{background:var(--navy);border-bottom:4px solid #ffb52e;padding:12px 0}}header a{{display:inline-flex;align-items:center;gap:10px;text-decoration:none}}header img{{width:auto;border-radius:0;display:block}}header .lm{{height:30px;background:#fff;border-radius:8px;padding:4px 6px;box-sizing:content-box}}header .lw{{height:21px}}
h1{{font-size:clamp(30px,4.4vw,44px);line-height:1.3;font-weight:800;margin:22px 0 10px}}h2{{margin:34px 0 8px;font-size:22px;border-top:1px solid var(--rule);padding-top:20px}}
.dek{{font-size:19px;color:var(--mute)}}.meta,.cap{{font-size:13px;color:var(--mute)}}img{{width:100%;height:auto;border-radius:12px;display:block}}
.src{{background:var(--card);border-radius:8px;padding:14px 18px;font-size:14px;margin:24px 0}}
.langs a{{display:inline-block;margin:0 8px 8px 0;padding:6px 14px;border:1px solid var(--rule);border-radius:999px;text-decoration:none;font-size:14px;font-weight:600}}
footer{{border-top:1px solid var(--rule);margin-top:30px;padding:18px 0;font-size:13px;color:var(--mute)}}footer a{{margin-right:14px;display:inline-block}}
.hear{{display:inline-flex;align-items:center;gap:8px;min-height:48px;padding:8px 20px;border:0;border-radius:999px;background:#ffb52e;color:#24160c;font:800 17px/1.2 Mukta,sans-serif;cursor:pointer}}.hear svg{{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}}
@media(max-width:760px){{article>img{{width:100vw;max-width:none;margin-inline:-18px;border-radius:0}}}}
{BNAV_CSS}</style>
</head>
<body>
<header><div class="w"><a href="{up or './'}"><img class="lm" src="{up}brand/logo-mark.png" alt="" width="62" height="38"><img class="lw" src="{up}brand/logo-word-dark.png" alt="Newswalas" width="197" height="21"></a></div></header>
<main class="w">
{inner}
</main>
<footer><div class="w"><a href="{up}about.html">हमारे बारे में</a><a href="{up}editorial-standards.html">संपादकीय मानक</a><a href="{up}corrections.html">सुधार और शिकायत</a><a href="{up}privacy.html">गोपनीयता नीति</a><a href="{up}terms.html">उपयोग की शर्तें</a><a href="{up}advertise.html">विज्ञापन दें</a><a href="{up}contact.html">संपर्क</a><br>© {dt.date.today().year} Newswalas</div></footer>
{BNAV}
<script src="{up}listen.js"></script>
</body>
</html>
"""


def policy_page(key, cfg, stories, photos):
    url = f"{cfg['base_url']}{key}.html"
    if key == "photo-credits":
        items = "".join(
            f'<li>{esc(photos[s["id"]][0])} Photo: {esc(photos[s["id"]][1])}.</li>' if not photos[s["id"]][2] else  # supplied photo
            f'<li>{esc(photos[s["id"]][0])} Photo: {esc(photos[s["id"]][1])}, <a href="{esc(photos[s["id"]][3])}" rel="noopener">{esc(photos[s["id"]][2])}</a>, '
            + ", ".join(f'<a href="https://commons.wikimedia.org/wiki/File:{esc(f.replace(" ", "_"))}" rel="noopener">source</a>'
                        for f in photos[s["id"]][4].split("|")) + ".</li>"  # two files when photos stand side by side
            for s in stories if photos.get(s["id"]))
        inner = ("<h1>फ़ोटो साभार</h1><p>तस्वीरें विकिमीडिया कॉमन्स और भारत सरकार की जारी की गई फ़ोटो से ली गई हैं, "
                 "जिन्हें खुले लाइसेंस (क्रिएटिव कॉमन्स और गवर्नमेंट ओपन डेटा लाइसेंस – इंडिया) के तहत इस्तेमाल किया जा सकता है।</p><h2 lang=\"en\">Photo credits</h2>"
                 f'<p lang="en">Photographs come from Wikimedia Commons and Government of India photo releases under open licences.</p><ul lang="en">{items}</ul>')
        return shell("फ़ोटो साभार", "Photo credits", url, "hi", inner)
    th, te, bh, be = POLICY[key]
    f = _fill(cfg)
    inner = f'<h1>{th}</h1>{bh.format(**f)}<h2 lang="en">{te}</h2><div lang="en">{be.format(**f)}</div>'
    return shell(th, te, url, "hi", inner)

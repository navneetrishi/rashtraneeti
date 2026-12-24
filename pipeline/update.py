"""Hourly Newswalas update.

1. Read headlines from public feeds (PIB, AIR News, Google News searches for India and each state).
2. Ask Claude to pick the most newsworthy stories, across all sections, not yet covered, and write short briefs.
3. For each pick, Claude researches it on the web, writes an original 350-450 word article with
   linked sources, picks a freely licensed Wikimedia Commons photo and, for state stories,
   translates the article into the state's language.
4. Rebuild site/news.js, which the static site reads.

Spending is tracked in data/state.json and kept inside config.MONTHLY_BUDGET_USD.
Run from the repository root: python pipeline/update.py   (needs ANTHROPIC_API_KEY)
"""
import calendar
import datetime as dt
import hashlib
import html
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
import config  # noqa: E402
import sitegen  # noqa: E402
from states import BY_KEY, STATES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA, SITE = os.path.join(ROOT, "data"), os.path.join(ROOT, "site")
# How Hindi must be written (simple, conversational); given to the writer with every story.
HINDI_STYLE = open(os.path.join(ROOT, "HINDI_STYLE.md"), encoding="utf-8").read()
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
UA = {"User-Agent": "NewswalasBot/1.0 (+https://github.com/rashtraneeti; static news site)"}
NOW = dt.datetime.now(dt.timezone.utc)
DRY = "--dry-run" in sys.argv  # fetch feeds and rebuild the site without calling Claude

CATEGORIES = ["Parliament", "Elections", "Government", "Parties", "Courts and law", "Economy and policy",
              "Security", "Governance", "Society and politics"]
# Sections of the portal: key, English name, Hindi name. Politics is the default for stories without a section.
SECTIONS = [("politics", "Politics", "राजनीति"), ("india", "India", "देश"), ("world", "World", "दुनिया"),
            ("business", "Business", "कारोबार"), ("sports", "Sports", "खेल"), ("entertainment", "Entertainment", "मनोरंजन"),
            ("tech", "Tech and science", "टेक और विज्ञान"), ("health", "Health", "सेहत"),
            ("education", "Education and jobs", "शिक्षा और नौकरी")]
SECTION_KEYS = [k for k, *_ in SECTIONS]
ILLUSTRATIONS = ["parliament", "dome", "rally", "ballot", "alliance", "protest", "chart"]


def ist(t):
    """Story timestamps are stored as IST ISO strings so they sort and compare as text."""
    return t.astimezone(IST).isoformat(timespec="seconds")


def log(*a):
    print(*a, flush=True)


def load(name, default):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def save(name, obj):
    p = os.path.join(DATA, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def http_get(url, timeout=30):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


# ---------------------------------------------------------------- budget

def budget(state):
    month = NOW.strftime("%Y-%m")
    if state.get("month") != month:
        state.update(month=month, spent=0.0)
    days = calendar.monthrange(NOW.year, NOW.month)[1]
    end = dt.datetime(NOW.year, NOW.month, days, 23, 59, tzinfo=dt.timezone.utc)
    runs_left = max(1, int((end - NOW).total_seconds() // 3600) + 1)
    left = max(0.0, config.MONTHLY_BUDGET_USD - state["spent"])
    return left / runs_left, left


def cost_of(usage):
    p = config.PRICES.get(config.MODEL, config.PRICES["claude-opus-5-5"])
    c = (usage.input_tokens * p["in"] + usage.output_tokens * p["out"]
         + (getattr(usage, "cache_read_input_tokens", 0) or 0) * p["cache_read"]
         + (getattr(usage, "cache_creation_input_tokens", 0) or 0) * p["cache_write"]) / 1e6
    stu = getattr(usage, "server_tool_use", None)
    if stu:
        c += (getattr(stu, "web_search_requests", 0) or 0) * config.WEB_SEARCH_USD
    return c


# ---------------------------------------------------------------- feeds

def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", t.lower()).strip()


def key_of(title):
    return hashlib.sha1(norm(title)[:90].encode()).hexdigest()[:16]


def read_feeds(state):
    import feedparser
    feeds = [(src, url, "national") for src, url in config.NATIONAL_FEEDS]
    cur = state.get("state_cursor", 0)
    for i in range(config.STATES_PER_RUN):
        k, name, *_ = STATES[(cur + i) % len(STATES)]
        feeds.append(("Google News", config.gnews(f'"{name}" news OR minister OR police OR assembly'), k))
    state["state_cursor"] = (cur + config.STATES_PER_RUN) % len(STATES)
    rotated = {f[2] for f in feeds}
    for k in getattr(config, "PRIORITY_STATES", []):
        if k in BY_KEY and k not in rotated:
            feeds.append(("Google News", config.gnews(f'"{BY_KEY[k][1]}" news OR minister OR police OR assembly'), k))

    seen, out, keys = state.setdefault("seen", {}), [], set()
    cutoff = NOW - dt.timedelta(hours=36)
    for src, url, region in feeds:
        try:
            f = feedparser.parse(http_get(url))
        except Exception as e:  # one bad feed must not stop the run
            log("feed failed", src, url[:80], e)
            continue
        for e in f.entries[:25]:
            title = html.unescape(e.get("title", "")).strip()
            if not title:
                continue
            pub = e.get("published_parsed") or e.get("updated_parsed")
            if pub and dt.datetime(*pub[:6], tzinfo=dt.timezone.utc) < cutoff:
                continue
            k = key_of(re.sub(r"\s+-\s+[^-]+$", "", title))
            if k in seen or k in keys:
                continue
            keys.add(k)
            outlet = e.get("source", {}).get("title") if isinstance(e.get("source"), dict) else None
            out.append({"key": k, "title": title, "outlet": outlet or src, "link": e.get("link", ""),
                        "feed": region,
                        "time": dt.datetime(*pub[:6]).strftime("%d %b %H:%M UTC") if pub else ""})
    log(f"{len(out)} new headlines from {len(feeds)} feeds")
    return out[:260]


# ---------------------------------------------------------------- Claude

def client():
    import anthropic
    return anthropic.Anthropic(max_retries=3, timeout=600)


def create(cl, **kw):
    """One Messages call, with server-side fallback where the model supports it."""
    kw.setdefault("model", config.MODEL)
    oc = kw.setdefault("output_config", {})
    oc.setdefault("effort", config.EFFORT)
    if config.MODEL in ("claude-opus-5-5", "claude-sonnet-5-5"):
        return cl.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
    return cl.beta.messages.create(**kw)


def final_json(resp):
    if resp.stop_reason == "refusal":
        raise RuntimeError("declined by the model")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("ran out of tokens")
    text = "".join(b.text for b in resp.content if b.type == "text")
    return json.loads(text)


REGIONS = ["national"] + [s[0] for s in STATES]

SELECT_SYSTEM = """You are the news editor of Newswalas, an Indian daily news site.
You get a list of fresh headlines from public feeds. Choose the stories worth a full article, and tag each with a
section: politics (government, Parliament, parties, elections, policy), india (other national news), world (news
that matters to Indian readers), business, sports, entertainment (Hindi and regional cinema, OTT, music), tech
(technology and science, including ISRO), health, or education (exams, results, admissions, recruitment).
About a third of picks should be politics; spread the rest across sections, national news and different states.
Give extra weight to the Hindi-belt states (Uttar Pradesh, Bihar, Madhya Pradesh, Chhattisgarh, Delhi, Himachal
Pradesh, Uttarakhand, Punjab, Rajasthan, Haryana, Jharkhand): about half of the state picks should come from them.
Prefer stories with real developments, official actions or statements, and broad interest. Skip celebrity gossip,
opinion pieces, horoscopes, and anything already covered in the recent stories list unless there
is a substantial new development (then pick it as a follow-up and say what is new in the topic).
Group headlines about the same event into one pick. Tag each pick 'national' if it matters across India, or with the
one state or UT it is about. Importance is 1 (minor) to 5 (top story of the day).
Also write short briefs for other notable items you did not pick: one factual sentence each, in your own words,
never copying a headline or naming a news outlet, with the same sentence in simple, conversational Hindi (text_hi), written from the
meaning the way a Hindi news site would say it, not translated word for word."""


def select(cl, cands, recent, n_picks):
    lines = [f"[{i}] ({c['feed']}) {c['title']} | {c['outlet']} | {c['time']}" for i, c in enumerate(cands)]
    rec = "\n".join(f"- {s['h']} ({s.get('st') or 'national'}, {s['t']})" for s in recent) or "- none"
    schema = {"type": "object", "additionalProperties": False, "required": ["picks", "briefs"], "properties": {
        "picks": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                  "required": ["headlines", "region", "section", "category", "importance", "topic"], "properties": {
                      "headlines": {"type": "array", "items": {"type": "integer"}},
                      "region": {"type": "string", "enum": REGIONS},
                      "section": {"type": "string", "enum": SECTION_KEYS},
                      "category": {"type": "string", "description": "For politics one of " + ", ".join(CATEGORIES)
                                   + "; for other sections a short label such as Cricket, Markets or Films"},
                      "importance": {"type": "integer"},
                      "topic": {"type": "string"}}}},
        "briefs": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                   "required": ["region", "text", "text_hi"], "properties": {
                       "region": {"type": "string", "enum": REGIONS}, "text": {"type": "string"},
                       "text_hi": {"type": "string"}}}}}}
    resp = create(cl, max_tokens=8000, system=SELECT_SYSTEM,
                  output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
                  messages=[{"role": "user", "content":
                             f"Recent Newswalas stories (last 48 hours):\n{rec}\n\nFresh headlines:\n" + "\n".join(lines)
                             + f"\n\nPick up to {n_picks} stories, most important first, and up to {config.MAX_BRIEFS} briefs."}])
    return final_json(resp), cost_of(resp.usage)


WRITE_SYSTEM = f"""You are a senior reporter at Newswalas, an independent Indian news site.
Write one original news article about the story you are given.

Research:
- Use web_search to find current reporting and, wherever possible, primary public sources: PIB releases,
  ministry, state government and Election Commission statements, Sansad and legislature records, court orders,
  AIR News / DD News, party statements, company filings, sports bodies' official results, and ISRO or other agency releases. Use web_fetch to read the most useful pages.
- Check the key facts (names, posts, numbers, dates) against at least two sources where you can.

Writing rules (these protect the site legally and editorially):
- Write entirely in your own words. Never copy or closely paraphrase sentences from any source, and never
  reproduce text from wire agencies such as PTI, ANI, IANS or Reuters. Short direct quotes from people
  (under 25 words, in quotation marks, attributed) are fine.
- Report only facts the sources support. No speculation, no opinion, no loaded words; give each side's position
  fairly. Attribute claims to whoever made them ("the Congress said", "police said", "according to the Election Commission").
- Never name a news outlet, agency or website as a source in the headline, dek, body, caption or any translation: no "Amar Ujala
  reported", "according to ANI", "as per Dainik Bhaskar". If a claim is unconfirmed and nobody can be named, write
  "reports said" once. The outlets you used go only in the sources list.
- Indian English, newspaper style: a clear factual headline (under 110 characters), a one-sentence dek
  (standfirst), then a body of {config.MIN_WORDS}-{config.MAX_WORDS} words in 6-9 paragraphs. The first paragraph says what
  happened, who, where and when. Later paragraphs give background, reactions and what happens next.
- Use dates rather than words like "yesterday". Do not mention Newswalas' own process.
- List 2-5 sources you actually relied on, with the page title (prefixed by the outlet or body) and its exact URL.

Photo:
- Call search_commons with 1-3 short queries (a person's name, a building such as "Vidhana Soudha", an institution)
  and choose the one photo that best and truthfully fits. Prefer recent photos of the people or places in the
  story. Use only a file name returned by the tool. Write a factual caption from the photo's own description,
  and add "File photo." when it was not taken at this event. Set crop to a CSS object-position such as
  "center 30%" for portraits, or "" otherwise. If nothing fits, return an empty file name.
- Also choose a fallback illustration kind and hue (0-359)."""


def commons_tool(cache):
    def run(query):
        params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": "6",
                  "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": "12", "prop": "imageinfo",
                  "iiprop": "url|extmetadata|size", "iiurlwidth": "1280"}
        try:
            data = json.loads(http_get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)))
        except Exception as e:
            return f"Search failed: {e}"
        out = []
        for p in sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
            ii = (p.get("imageinfo") or [{}])[0]
            md = ii.get("extmetadata", {})
            v = lambda k: re.sub(r"<[^>]+>", "", html.unescape(md.get(k, {}).get("value", ""))).strip()
            lic = v("LicenseShortName")
            if md.get("NonFree", {}).get("value") == "true" or not re.match(
                    r"(?i)^(cc0|cc[ -]by|public domain|pd|godl|attribution)", lic):
                continue
            if ii.get("width", 0) < 800 or not ii.get("thumburl"):
                continue
            name = p["title"].split(":", 1)[1]
            cache[name] = {"url": ii["thumburl"], "author": v("Artist")[:120] or "Unknown", "licence": lic,
                           "licence_url": md.get("LicenseUrl", {}).get("value", "") or
                           ("https://www.data.gov.in/Godl" if "GODL" in lic.upper() else
                            "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(name.replace(" ", "_")))}
            out.append({"file": name, "description": v("ImageDescription")[:300], "date": v("DateTimeOriginal")[:20],
                        "author": cache[name]["author"], "licence": lic, "size": f"{ii['width']}x{ii['height']}"})
            if len(out) >= 8:
                break
        return json.dumps(out, ensure_ascii=False) if out else "No freely licensed photos found. Try another query."
    return run


LICENCE_OK = r"(?i)^(cc0|cc[ -]by|public domain|pd|godl|attribution)"


def commons_file(name):
    """Licence, author and a 1280px URL for one Commons file, or None if it is missing or not free."""
    params = {"action": "query", "format": "json", "titles": "File:" + name, "prop": "imageinfo",
              "iiprop": "url|extmetadata|size", "iiurlwidth": "1280"}
    try:
        data = json.loads(http_get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)))
    except Exception as e:
        log("commons lookup failed", e)
        return None
    for p in data.get("query", {}).get("pages", {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        v = lambda k: re.sub(r"<[^>]+>", "", html.unescape(md.get(k, {}).get("value", ""))).strip()
        lic = v("LicenseShortName")
        if not ii.get("thumburl") or md.get("NonFree", {}).get("value") == "true" or not re.match(LICENCE_OK, lic):
            return None
        return {"url": ii["thumburl"], "author": v("Artist")[:120] or "Unknown", "licence": lic,
                "licence_url": md.get("LicenseUrl", {}).get("value", "") or
                ("https://www.data.gov.in/Godl" if "GODL" in lic.upper() else
                 "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(name.replace(" ", "_")))}
    return None


def person_photo(name):
    """The free photo Wikipedia shows for a person (or place), as a Commons file name, or None.
    English Wikipedia first, then Hindi. Uses the page's lead image, which is the most reliable
    picture of the person the article is about."""
    for wiki in ("en", "hi"):
        params = {"action": "query", "format": "json", "titles": name, "redirects": "1", "prop": "pageimages",
                  "piprop": "name", "pilicense": "free"}
        try:
            data = json.loads(http_get(f"https://{wiki}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)))
        except Exception as e:
            log("wikipedia lookup failed", e)
            continue
        for p in data.get("query", {}).get("pages", {}).values():
            f = p.get("pageimage")
            if f and f.lower().endswith((".jpg", ".jpeg")):
                return f.replace("_", " ")
    return None


def article_schema(lang):
    """lang: the state's own language code for non-Hindi states, else None. Every story gets a Hindi version."""
    para = {"type": "array", "items": {"type": "string"}}
    props = {
        "headline": {"type": "string"}, "dek": {"type": "string"}, "body": para,
        "sources": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                    "required": ["name", "url"], "properties": {"name": {"type": "string"}, "url": {"type": "string"}}}},
        "photo": {"type": "object", "additionalProperties": False, "required": ["file", "caption", "crop"],
                  "properties": {"file": {"type": "string"}, "caption": {"type": "string"}, "crop": {"type": "string"}}},
        "illustration": {"type": "object", "additionalProperties": False, "required": ["kind", "hue"],
                         "properties": {"kind": {"type": "string", "enum": ILLUSTRATIONS}, "hue": {"type": "integer"}}},
    }
    props["hindi"] = {"type": "object", "additionalProperties": False, "required": ["headline", "dek", "body"],
                      "properties": {"headline": {"type": "string"}, "dek": {"type": "string"}, "body": para}}
    if lang:
        props["translation"] = {"type": "object", "additionalProperties": False, "required": ["headline", "dek", "body"],
                                "properties": {"headline": {"type": "string"}, "dek": {"type": "string"}, "body": para}}
    return {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}


def write_story(cl, pick, cands, recent):
    region = pick["region"]
    st = BY_KEY.get(region)
    heads = "\n".join(f"- {cands[i]['title']} ({cands[i]['outlet']}, {cands[i]['time']}) {cands[i]['link']}"
                      for i in pick["headlines"] if 0 <= i < len(cands))
    task = (f"Story: {pick['topic']}\nRegion: {st[1] if st else 'National'}\nSection: {pick.get('section', 'politics')}\n"
            f"Category: {pick['category']}\n"
            f"Today is {NOW.astimezone(IST):%A, %d %B %Y, %I:%M %p} IST.\n\nHeadlines that flagged it:\n{heads}\n\n"
            "Related stories we already published (do not repeat them; link back only by context):\n"
            + ("\n".join(f"- {s['h']}" for s in recent[:15]) or "- none"))
    task += ("\n\nNewswalas' main language is Hindi. After writing the English article, write the headline, "
             "dek and every paragraph again in simple, conversational Hindi (Devanagari) in the 'hindi' field, one "
             "paragraph per English paragraph, keeping names, numbers and quotes accurate. Write from the meaning, "
             "never word for word, and follow this style guide:\n\n" + HINDI_STYLE)
    if st and st[2] != "hi":
        task += (f"\n\nAlso translate the headline, dek and every paragraph into "
                 f"{st[3]} for readers in {st[1]} in the 'translation' field. Use the script and "
                 f"spellings local newspapers use, and keep one translated paragraph per English paragraph.")
    cache = {}
    run_commons = commons_tool(cache)
    tools = [
        {"type": "web_search_20260318", "name": "web_search", "max_uses": 5, "user_location": {"type": "approximate", "country": "IN"}},
        {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": 4, "max_content_tokens": 6000},
        {"name": "search_commons", "description": "Search Wikimedia Commons for freely licensed photos. "
         "Returns file names, descriptions, dates, authors and licences.", "strict": True,
         "input_schema": {"type": "object", "additionalProperties": False, "required": ["query"],
                          "properties": {"query": {"type": "string", "description": "A short search, e.g. a person's full name"}}}},
    ]
    messages, cost, container = [{"role": "user", "content": task}], 0.0, None
    for _ in range(12):
        kw = dict(max_tokens=16000, tools=tools, messages=messages,
                  system=[{"type": "text", "text": WRITE_SYSTEM, "cache_control": {"type": "ephemeral"}}],
                  output_config={"format": {"type": "json_schema", "schema": article_schema(st[2] if st and st[2] != "hi" else None)}})
        if container:
            kw["container"] = container
        resp = create(cl, **kw)
        cost += cost_of(resp.usage)
        if getattr(resp, "container", None):
            container = resp.container.id
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "pause_turn":
            continue
        if resp.stop_reason == "tool_use":
            results = []
            for b in resp.content:
                if b.type == "tool_use":
                    q = b.input.get("query", "") if isinstance(b.input, dict) else ""
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": run_commons(q)})
            messages.append({"role": "user", "content": results})
            continue
        return final_json(resp), cache, cost
    raise RuntimeError("too many turns")


# ---------------------------------------------------------------- stories

def slug(text, taken):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(s) > 60:
        s = s[:61].rsplit("-", 1)[0]
    s = s or "story"
    base, i = s, 2
    while s in taken or sitegen.page_exists(s):  # never reuse an old story's page
        s, i = f"{base}-{i}", i + 1
    return s


def save_pair(sid, p, cache):
    """Two photos side by side (pair.py), credited to both: [caption, authors, licences, licence page, "a.jpg|b.jpg", crop]."""
    import tempfile
    import pair
    metas = [cache.get(f) for f in p["pair"]]
    if None in metas:
        return None
    try:
        with tempfile.TemporaryDirectory() as tmp:
            paths = [os.path.join(tmp, f"{i}.jpg") for i in range(2)]
            for path, m in zip(paths, metas):
                open(path, "wb").write(http_get(m["url"], 60))
            if not pair.compose(*paths, os.path.join(SITE, "img", sid + ".jpg"), p.get("faces") or ("only", "only")):
                log("  no clear face for a side-by-side photo:", " | ".join(p["pair"]))
                return None
    except Exception as e:
        log("side-by-side photo failed", e)
        return None
    a, b = metas
    return [p["caption"].strip(), f"{a['author']} (left), {b['author']} (right)", " and ".join(dict.fromkeys([a["licence"], b["licence"]])),
            a["licence_url"], "|".join(f.replace(" ", "_") for f in p["pair"]), ""]


def save_photo(sid, art, cache):
    p = art.get("photo") or {}
    supplied = p.get("upload")
    meta = cache.get(p.get("file", ""))
    if not meta and not supplied:
        return None
    if p.get("pair") and not supplied:
        ph = save_pair(sid, p, cache)
        if ph:
            return ph
        p["caption"] = p.get("alone") or p["caption"]  # no clear face in one of them: show the first photo alone
    try:
        from PIL import Image
        if supplied:  # a photo the editor sent, pushed to inbox/uploads/
            src = os.path.join(ROOT, "inbox", "uploads", os.path.basename(supplied))
        else:
            src = io.BytesIO(http_get(meta["url"], 60))
        im = Image.open(src).convert("RGB")
        im.thumbnail((1280, 1280))
        path = os.path.join(SITE, "img", sid + ".jpg")
        im.save(path, "JPEG", quality=80, optimize=True, progressive=True)
    except Exception as e:
        log("photo download failed", e)
        return None
    import focus  # keep the faces in the cropped 16:9 picture; the writer's crop only when no face is found
    crop = focus.focus(path, p.get("crop", ""))
    if supplied:  # no licence or Commons page: an empty licence tells the site to show only the credit
        return [p["caption"].strip(), p.get("credit") or "By special arrangement", "", "", "supplied:" + sid, crop]
    return [p["caption"].strip(), meta["author"], meta["licence"], meta["licence_url"],
            p["file"].replace(" ", "_"), crop]


def to_story(art, pick, cache, taken):
    words = len(" ".join(art["body"]).split())
    if words < config.MIN_WORDS - 60:
        raise RuntimeError(f"article too short ({words} words)")
    srcs = [s for s in art["sources"] if s["url"].startswith("http")]
    if not srcs:
        raise RuntimeError("no sources")
    sid = slug(art["headline"], taken)
    t = NOW.astimezone(IST)
    st = BY_KEY.get(pick["region"])
    sec = pick.get("section") or "politics"
    if sec not in SECTION_KEYS:
        raise RuntimeError(f"unknown section {sec}")
    pol = sec == "politics" and pick["category"] not in ("Parliament", "Elections")
    story = {"id": sid, "cat": st[1] if st and pol else pick["category"],
             "t": f"{t.day} {t:%b}, {t.strftime('%I:%M %p').lstrip('0')}", "ts": ist(t),
             "imp": pick["importance"], "art": [art["illustration"]["kind"], art["illustration"]["hue"] % 360],
             "h": art["headline"].strip(), "d": art["dek"].strip(), "b": [p.strip() for p in art["body"] if p.strip()],
             "s": [{"n": s["name"], "u": s["url"]} for s in srcs[:5]]}
    if sec != "politics":
        story["sec"] = sec
    pack = lambda v: {"h": v["headline"], "d": v["dek"], "b": [p for p in v["body"] if p.strip()]}
    hi = art.get("hindi") or (art.get("translation") if st and st[2] == "hi" else None)
    if hi and hi.get("body"):
        story["hi"] = pack(hi)
    if st:
        story["st"] = st[0]
        tr = art.get("translation")
        if st[2] != "hi" and tr and tr.get("body"):
            story["tr"] = pack(tr)
    else:
        story["nat"] = 1
    ph = save_photo(sid, art, cache)
    if ph:
        story["ph"] = ph
    return story


def set_lead(stories):
    """The home page lead: the most important recent story, with freshness weighted strongly so the
    lead changes as new stories arrive. Stories with a real photo are preferred."""
    for s in stories:
        s.pop("lead", None)
    now = NOW.astimezone(IST)

    def score(s):
        try:
            age = (now - dt.datetime.fromisoformat(s["ts"])).total_seconds() / 3600
        except Exception:
            age = 99
        return s.get("imp", 3) - age / 2
    recent = [s for s in stories if "ev" not in s]
    pool = [s for s in recent if s.get("ph")] or recent or stories
    if pool:
        max(pool, key=score)["lead"] = 1


def prune(stories):
    keep, old = stories[:config.KEEP_ON_SITE], stories[config.KEEP_ON_SITE:]
    for s in old:
        month = s["ts"][:7]
        arc = load(f"archive/{month}.json", [])
        arc.append(s)
        save(f"archive/{month}.json", arc)
        # Keep the photo: the story's own page (site/<category>/<id>.html) stays online and shows it.
    return keep


# ---------------------------------------------------------------- site

def build_site(stories, briefs):
    news = []
    photos = {}
    for s in stories:
        n = {k: v for k, v in s.items() if k not in ("ph", "s")}  # sources stay in data/, not on the site
        if s.get("ph") and os.path.exists(os.path.join(SITE, "img", s["id"] + ".jpg")):
            photos[s["id"]] = s["ph"]
        news.append(n)
    stamp = NOW.isoformat(timespec="seconds")
    js = ("/* Newswalas, generated by pipeline/update.py. Stories are written from facts in public sources. */\n"
          f"window.UPDATED={json.dumps(stamp)};\n"
          f"window.NEWS={json.dumps(news, ensure_ascii=False)};\n"
          f"window.BRIEFS={json.dumps(briefs, ensure_ascii=False)};\n"
          f"window.PHOTOS={json.dumps(photos, ensure_ascii=False)};\n")
    open(os.path.join(SITE, "news.js"), "w", encoding="utf-8").write(js)
    open(os.path.join(SITE, "version.txt"), "w").write(stamp)
    import timeline  # archive of past events: archive.js and archive.html
    arc_photos, arc_stories = timeline.build()
    cfg = sitegen.build(stories, photos, NOW, arc_photos, arc_stories)  # config.js, ads.txt, robots.txt, sitemap.xml, policy and story pages
    idx = os.path.join(SITE, "index.html")  # bust browser caches of news.js each hour (read after build, which sets the Google tags)
    page = open(idx, encoding="utf-8").read()
    page = re.sub(r'(news|config|today|archive)\.js\?v=[^"]*"', lambda m: f'{m.group(1)}.js?v={NOW:%Y%m%d%H%M}"', page)
    page = re.sub(r'<meta name="google-adsense-account" content="[^"]*">',
                  f'<meta name="google-adsense-account" content="{html.escape(cfg["adsense"]["client"])}">', page)
    open(idx, "w", encoding="utf-8").write(page)
    sitegen.category_pages(cfg)
    base = cfg["base_url"]
    # RSS feed of the latest stories (Hindi first, as on the site)
    items = "".join(
        f"<item><title>{html.escape((s.get('hi') or {}).get('h') or s['h'])}</title><link>{base}{sitegen.story_path(s)}</link><guid isPermaLink=\"false\">{s['id']}</guid>"
        f"<pubDate>{dt.datetime.fromisoformat(s['ts']).strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate>"
        f"<description>{html.escape((s.get('hi') or {}).get('d') or s['d'])}</description></item>" for s in stories[:40])
    open(os.path.join(SITE, "feed.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Newswalas</title>'
        f"<link>{base}</link><description>भारत की राजनीति, हर राज्य से</description>"
        f"{items}</channel></rss>")


def main():
    state = load("state.json", {})
    stories = load("stories.json", [])
    briefs = load("briefs.json", [])
    per_run, left = budget(state)
    log(f"Budget: ${left:.2f} left this month, ${per_run:.3f} for this run (spent ${state['spent']:.2f})")

    cands = read_feeds(state)
    run = {"at": NOW.isoformat(timespec="seconds"), "headlines": len(cands), "written": [], "errors": [], "cost": 0.0}
    avg = state.get("avg_story_cost", 0.15)
    # carry unspent money from quiet hours: allow up to 3x the hourly share, never more than what is left
    allowance = min(left, per_run * 3) if not DRY else 0
    n_picks = min(config.MAX_STORIES_PER_RUN, int(allowance / avg)) if allowance >= avg * 0.6 else 0
    if n_picks == 0 and allowance >= avg * 0.6:
        n_picks = 1

    if cands and n_picks and os.environ.get("ANTHROPIC_API_KEY"):
        cl = client()
        recent = [s for s in stories if s["ts"] >= ist(NOW - dt.timedelta(hours=48))]
        try:
            sel, c = select(cl, cands, recent, n_picks)
            run["cost"] += c
            picks = sorted(sel["picks"], key=lambda p: -p["importance"])
            log(f"Editor picked {len(picks)} stories, {len(sel['briefs'])} briefs (${c:.3f})")
            if sel["briefs"]:
                briefs = [[("National" if b["region"] == "national" else BY_KEY[b["region"]][1]), b["text"], b["text_hi"]]
                          for b in sel["briefs"]][:config.MAX_BRIEFS]
            taken = {s["id"] for s in stories}
            for pick in picks[:n_picks]:
                if run["cost"] + avg > allowance and run["written"]:
                    log("Budget for this run used; remaining picks wait for the next run")
                    break
                try:
                    art, cache, c = write_story(cl, pick, cands, recent)
                    run["cost"] += c
                    story = to_story(art, pick, cache, taken)
                    taken.add(story["id"])
                    stories.insert(0, story)
                    recent.insert(0, story)
                    run["written"].append(story["id"])
                    state["avg_story_cost"] = round(0.7 * avg + 0.3 * c, 4)
                    log(f"  + {story['id']} ({len(' '.join(story['b']).split())} words, "
                        f"{'photo' if 'ph' in story else 'illustration'}, {'Hindi' if 'hi' in story else 'no Hindi'}{', +' + story['st'] if 'tr' in story else ''}, ${c:.3f})")
                except Exception as e:
                    run["errors"].append(f"{pick['topic'][:60]}: {e}")
                    log("  ! failed:", pick["topic"][:60], e)
                for i in pick["headlines"]:
                    if 0 <= i < len(cands):
                        state["seen"][cands[i]["key"]] = run["at"]
            picked = {i for p in picks[:n_picks] for i in p["headlines"]}
            for i, cnd in enumerate(cands):  # headlines the editor passed over are not offered again
                if i not in picked and all(i not in p["headlines"] for p in picks[n_picks:]):
                    state["seen"][cnd["key"]] = run["at"]
        except Exception as e:
            if type(e).__name__ == "AuthenticationError":
                log("The ANTHROPIC_API_KEY secret was rejected: skipping automatic stories this hour")
            else:
                run["errors"].append(f"selection: {e}")
                log("selection failed:", e)
    elif not os.environ.get("ANTHROPIC_API_KEY"):
        log("ANTHROPIC_API_KEY is not set: rebuilding the site without new stories")

    state["spent"] = round(state["spent"] + run["cost"], 4)
    run["cost"] = round(run["cost"], 4)
    state["seen"] = {k: v for k, v in state["seen"].items() if v >= (NOW - dt.timedelta(days=4)).isoformat()}
    state["runs"] = (state.get("runs", []) + [run])[-200:]
    stories.sort(key=lambda s: s["ts"], reverse=True)
    stories = prune(stories)
    set_lead(stories)
    save("stories.json", stories)
    save("briefs.json", briefs)
    save("state.json", state)
    build_site(stories, briefs)
    log(f"Done: {len(run['written'])} new stories, ${run['cost']:.3f} this run, ${state['spent']:.2f} this month")


if __name__ == "__main__":
    main()

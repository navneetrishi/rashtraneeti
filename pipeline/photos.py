"""Choose an event-specific, freely licensed photo for a story, without reusing the site's photos.

How a photo is chosen (publish_inbox.photo_for calls pick()):
  0. A headline about two leaders gets both: a photo of them together, or one of each side by side (together()).
  1. photo.file named in the draft: used as is, if Commons confirms it is free (the writer looked at it).
  2. Otherwise every query is searched on Wikimedia Commons: the draft's own queries ({"q"} and {"person"}),
     then queries made from the names in the headline (places, events, schemes, institutions).
     Each candidate photo is scored by how many words of the headline and dek appear in its file name and
     description, so a photo of the event or place in the story beats a generic portrait.
     A photo already used by another story scores much lower (and one used in the same state lower still),
     so stories stop sharing the same few portraits and landmarks.
  3. Only then the landmark list for the story's state (publish_inbox.FALLBACK), least-used first.
"""
import collections
import glob
import json
import os
import re
import time
import urllib.parse

import update as U

API = "https://commons.wikimedia.org/w/api.php?"
SKIP = ("map", "constituenc", "locator", "logo", "flag of", "emblem", "seal of", "coat of arms", "signature",
        "diagram", "chart", "graph", "poster", "stamp", "banknote", "screenshot", "mhnt", "specimen", "dorsal",
        "ventral", "sculpture", "museum", "inscription", "census")
STOP = set("""a an the and or of in on at to for from by with as is are was were be been it its this that these those
into over under after before about than then their there they them his her he she we our you your who whom which
what when where why how not no yes also more most less least very much many all any some each other such only own
same so too can will would should could may might must shall do does did done has have had having says said say
tells told asks asked calls called wants new first last one two three four five six seven eight nine ten lakh
crore rs per cent percent year years day days today week month govt government state states chief minister cm
union centre central national india indian launches launch opens open lays laid stone works worth projects
project scheme schemes plan plans meets meet amid gets get set sets takes take makes make goes back up down
out off still just like near among under via news report reports latest live update file photo photos jpg jpeg
png image india's state's shri smt dr hon hon'ble jan feb mar apr may jun jul aug sep oct nov dec""".split())


def words(text):
    return {w for w in re.findall(r"[a-z][a-z'\-]{2,}", (text or "").lower().replace("_", " ")) if w not in STOP}


def all_stories():
    """Every story with a page: the front page, stories that have left it (data/archive) and past events (data/timeline)."""
    out = U.load("stories.json", [])
    for folder in ("archive", "timeline"):
        for f in sorted(glob.glob(os.path.join(U.DATA, folder, "*.json"))):
            try:
                out += json.load(open(f, encoding="utf-8"))
            except (OSError, ValueError):
                pass
    return out


class Used:
    """How often each Commons file is already used on the site, overall and per region."""

    def __init__(self, stories=None):
        self.all, self.region = collections.Counter(), collections.defaultdict(collections.Counter)
        for s in stories if stories is not None else all_stories():
            if s.get("ph"):
                self.add(s["ph"][4], s.get("st") or "national")

    @staticmethod
    def key(name):
        return name.replace("_", " ").strip()

    def add(self, name, region):
        for k in map(self.key, name.split("|")):  # "a.jpg|b.jpg": two photos side by side
            self.all[k] += 1
            self.region[region][k] += 1

    def remove(self, name, region):
        for k in map(self.key, name.split("|")):
            self.all[k] -= 1
            self.region[region][k] -= 1

    def count(self, name):
        return self.all[self.key(name)]

    def penalty(self, name, region):
        k = self.key(name)
        return 6 * self.region[region][k] + 3 * (self.all[k] - self.region[region][k])


BANK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "photo_bank.json")
_bank = None


def bank():
    """photo_bank.json: {"Rahul Gandhi": [{"file", "caption", "for", "with", "face"}, ...]}. Free photos of the people,
    parties and institutions we write about most. Each one was looked at before it was added. "for": words of the
    stories it suits. "with": other well-known people in it. "face": where the leader is among the main faces ("only",
    "left" or "right"), so the leader can be cut out for a side-by-side picture."""
    global _bank
    if _bank is None:
        _bank = json.load(open(BANK_FILE, encoding="utf-8")) if os.path.exists(BANK_FILE) else {}
    return _bank


def bank_subject(file_name):
    """The bank entry a file belongs to ('Rahul Gandhi'), or None."""
    k = Used.key(file_name)
    return next((who for who, rows in bank().items() if any(Used.key(r["file"]) == k for r in rows)), None)


# How headlines name the people in the bank. A short form only counts when the story also gives the full name.
SHORT = {"Rahul Gandhi": ["Rahul"], "Priyanka Gandhi": ["Priyanka"], "Sonia Gandhi": ["Sonia"], "Mallikarjun Kharge": ["Kharge"],
         "K. C. Venugopal": ["Venugopal"], "Sachin Pilot": ["Pilot"], "Jairam Ramesh": ["Jairam"], "Akhilesh Yadav": ["Akhilesh"],
         "Yogi Adityanath": ["Yogi", "Adityanath"], "Amit Shah": ["Shah"], "Narendra Modi": ["Modi"], "Pushkar Singh Dhami": ["Dhami"],
         "Vishnu Deo Sai": ["Sai"], "Bhagwant Mann": ["Mann"], "Nitin Nabin": ["Nabin"], "Nayab Singh Saini": ["Saini", "Nayab Saini"],
         "Sukhvinder Singh Sukhu": ["Sukhu"], "Bhajan Lal Sharma": ["Bhajanlal", "Bhajan Lal"], "Samrat Choudhary": ["Samrat"],
         "Hemant Soren": ["Hemant Soren", "Soren"], "Suvendu Adhikari": ["Suvendu"], "Jayant Chaudhary": ["Jayant"],
         "Devendra Fadnavis": ["Fadnavis"], "Kumari Selja": ["Selja"], "Tejashwi Yadav": ["Tejashwi"], "Mayawati": ["Mayawati"],
         "Arvind Kejriwal": ["Kejriwal"], "Asaduddin Owaisi": ["Owaisi"], "Rajnath Singh": ["Rajnath"], "Mamata Banerjee": ["Mamata"],
         "Nitish Kumar": ["Nitish"], "Droupadi Murmu": ["Murmu"], "Mark Carney": ["Carney"], "Shivraj Singh Chouhan": ["Shivraj"],
         "Nitin Gadkari": ["Gadkari"], "C. P. Radhakrishnan": ["Radhakrishnan", "Vice President"]}


def person_at(who, text, full=""):
    """Where text (a headline) names a person, by full name or short form, or None. A short form is only that person
    when full (the whole story) has the full name, and is not part of another name ('Shah' in 'Shah Rukh Khan')."""
    m = re.search(r"\b" + re.escape(who) + r"\b", text)
    if m:
        return m.start()
    whole = norm(f"{text} {full}")
    if norm(who) not in whole and not (who == "Priyanka Gandhi" and " priyanka " in whole):
        return None
    for short in SHORT.get(who, []):
        for m in re.finditer(r"\b" + re.escape(short) + r"\b", text):
            after = re.match(r"\s+(Rukh|Khan|Singh|Yadav|Kumar|Sharma|Baba)\b", text[m.end():])
            before = re.search(r"\b(Balendra|Kalpana|Lalit|Om|Shivraj|Azam)\s+$", text[:m.start()])
            if not before and (not after or after.group(1) in who):
                return m.start()
    return None


def body_text(d):
    b = d.get("body") or ""
    return f"{d.get('headline')}. {d.get('dek')}. " + (" ".join(b) if isinstance(b, list) else str(b))


def headline_people(d):
    """The leaders in the bank that a draft's headline names, in the order it names them."""
    head, full = d.get("headline") or "", body_text(d)
    found = [(person_at(who, head, full), who) for who, rows in bank().items() if any(r.get("face") or r.get("with") for r in rows)]
    return [who for at, who in sorted((at, who) for at, who in found if at is not None)]


def outsiders(row, d):
    """Other well-known people in a bank photo ("with") whom the story's headline and dek do not name."""
    text = f"{d.get('headline')}. {d.get('dek')}"
    return [w for w in row.get("with", []) if person_at(w, text, body_text(d)) is None]


def bank_options(subject, used, d, avoid=()):
    """The subject's photos, best first: least used on the site, then most words in common with the story. A photo with
    someone else the story does not mention only comes after the subject's own photos have been used twice."""
    skip, story_w = {Used.key(a) for a in avoid if a}, words(f"{d.get('headline')} {d.get('dek')}")
    rows = [r for r in bank().get(subject, []) if Used.key(r["file"]) not in skip]
    return sorted(rows, key=lambda r: used.count(r["file"]) + (2 if outsiders(r, d) else 0)
                  - 0.6 * min(3, len(words(r["caption"] + " " + r.get("for", "")) & story_w)))


def bank_row(file_name):
    k = Used.key(file_name)
    return next((r for rows in bank().values() for r in rows if Used.key(r["file"]) == k), None)


def fresher(d, used):
    """When a draft names a bank photo that the site already shows, or that has someone in it the story is not about,
    a better bank photo of the same subject, or None."""
    name = d["photo"].get("file") or ""
    subject = bank_subject(name)
    if not subject:
        return None
    wrong = lambda r: 2 if outsiders(r, d) else 0
    now = used.count(name) + wrong(bank_row(name))
    options = bank_options(subject, used, d, avoid=(name,))
    return next((r for r in options if used.count(r["file"]) + wrong(r) < now), None)


def together(d, used):
    """For a headline about two leaders: a bank photo of both ([row]), or one photo of each to be shown side by side
    ([row, row], see pair.py). None when the headline names fewer than two, or the draft has its own photo of the
    event (a file that is not in the bank)."""
    who = headline_people(d)[:2]
    if len(who) < 2 or (d["photo"].get("file") and not bank_subject(d["photo"]["file"])):
        return None
    a, b = who
    both = [r for x, y in ((a, b), (b, a)) for r in bank().get(x, []) if y in r.get("with", []) and not outsiders(r, d)]
    both = [r for r in both if used.count(r["file"]) < 2]
    if both:
        return [min(both, key=lambda r: used.count(r["file"]))]
    # a photo of the leader alone, before one the leader has to be cut out of
    one = lambda x: min((r for r in bank()[x] if r.get("face")), key=lambda r: (r["face"] != "only", used.count(r["file"])), default=None)
    rows = [one(a), one(b)]
    return None if None in rows else rows


_cache = {}


def search(query, limit=25):
    """Freely licensed Commons JPEG photos for a query, in Commons' relevance order (cached per run)."""
    if query in _cache:
        return _cache[query]
    params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": "6",
              "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": str(limit), "prop": "imageinfo",
              "iiprop": "url|extmetadata|size", "iiurlwidth": "1280"}
    pages, more = {}, {}
    for _ in range(5):  # Commons sends the licence details of a long result list in several parts
        data = None
        for wait in (0, 5, 15, 40):
            time.sleep(wait or 0.3)
            try:
                data = json.loads(U.http_get(API + urllib.parse.urlencode({**params, **more})))
                if "error" not in data:
                    break
                U.log(f"  commons search '{query}': {data['error'].get('code')}")  # often "too busy": no photos listed, so try again
            except Exception as e:
                U.log(f"  commons search '{query}' failed: {e}")
        for k, v in (((data or {}).get("query") or {}).get("pages") or {}).items():
            pages.setdefault(k, {}).update(v)
        more = (data or {}).get("continue") or {}
        if not any(k.startswith("ii") for k in more):
            break
    if not pages:
        U.log(f"  commons search '{query}': nothing found")
    out = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        v = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", U.html.unescape(md.get(k, {}).get("value", "")))).strip()
        name = p["title"].split(":", 1)[1]
        lic = v("LicenseShortName")
        if not name.lower().endswith((".jpg", ".jpeg")) or any(x in name.lower() for x in SKIP):
            continue
        if md.get("NonFree", {}).get("value") == "true" or not re.match(U.LICENCE_OK, lic):
            continue
        if ii.get("width", 0) < 800 or not ii.get("thumburl") or ii.get("height", 0) > 2.2 * ii.get("width", 1):
            continue
        out.append({"file": name, "desc": v("ImageDescription")[:400], "date": v("DateTimeOriginal")[:10],
                    "meta": {"url": ii["thumburl"], "author": v("Artist")[:120] or "Unknown", "licence": lic,
                             "licence_url": md.get("LicenseUrl", {}).get("value", "") or
                             ("https://www.data.gov.in/Godl" if "GODL" in lic.upper() else
                              "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(name.replace(" ", "_")))}})
    _cache[query] = out
    return out


def headline_queries(headline, region):
    """Search phrases made from the names in a headline: runs of capitalised words, e.g. 'Kotdwar Bird Festival'."""
    region_name = (U.BY_KEY.get(region) or ["", "India"])[1]
    toks = re.findall(r"[A-Za-z][A-Za-z'\-\.]*|[^A-Za-z\s]+", headline)
    phrases, cur = [], []
    for i, t in enumerate(toks):
        cap = t[:1].isupper() and t.lower().replace("'s", "") not in STOP and (not t.isupper() or len(t) >= 3)
        if cap or (cur and t.lower() in ("of", "ki", "ka", "de")):
            cur.append(t.replace("'s", "").strip("'"))
        else:
            if cur:
                phrases.append(" ".join(cur))
            cur = []
    if cur:
        phrases.append(" ".join(cur))
    phrases = [p for p in dict.fromkeys(p.strip(" .") for p in phrases)
               if len(p) >= 3 and p.lower() not in STOP and p.lower() != region_name.lower()]
    out = []
    for p in sorted(phrases, key=lambda p: -len(p.split()))[:3]:
        out.append(p if len(p.split()) > 1 or region == "national" else f"{p} {region_name}")
    return out


GENERIC = set("""supreme high court courts assembly vidhan sabha cabinet police board airport budget bill bills session
mission policy election elections polls party congress bjp council house parliament lok rajya ministry department
office committee commission university school schools college hospital temple festival mela fair day""".split())
ABROAD = re.compile(r"(?i)\b(australia|united kingdom|london|brazil|brasil|united states|u\.s\.|usa|america|nepal|pakistan|"
                    r"bangladesh|sri lanka|canada|germany|france|china|japan|africa|egypt|europe|darwin|canberra)\b")


def anchors(headline, region):
    """Words that tie a photo to this story's place: the state's name, and names in the headline that are not
    generic institutions ('Kuno', 'Khajuraho', 'Auqib Nabi'). A photo must contain at least one."""
    out = []
    if region != "national":
        out.append(words((U.BY_KEY.get(region) or ["", ""])[1]))
    else:
        out += [{"india"}, {"indian"}, {"delhi"}, {"bharat"}]
    for p in headline_queries(headline, "national"):
        w = words(p)
        if w and not w <= GENERIC:
            out.append(w - GENERIC)
    return [a for a in out if a]


_NAME = r"((?:(?!(?:With|And|At|In|On|Of|The|During|Shri|Smt|During|Addressing|Meeting|Lok|Rajya|Vidhan|Bharatiya|Janata|National|Indian|India|Party|Uttar|Madhya|Andhra|Himachal|Arunachal|Tamil|West)\b)(?:[A-Z][a-z]+|[A-Z]\.)\s?){2,4})"
HONORIFIC = re.compile(r"(?:\b(?:Shri|Smt|Sh|Shrimati|Kumari|Dr|Mr|Mrs|Ms|Sardar|Sushri)\.?\s+|"
                       r"\b(?:President|Prime Minister|Vice[ -]President|Governor|Chief Minister|Minister|Speaker)"
                       r"(?:\s+of\s+[A-Z][a-z]+(?:\s[A-Z][a-z]+)?)?\s+)" + _NAME)
ALONGSIDE = re.compile(r"\b(?:with|and|&)\s+" + _NAME)


def named_people(text):
    """People a photo's file name or description names, in order, as (name, strong): 'Smt. Meira Kumar' ->
    ('meira kumar', True). Strong names follow an honorific or office (Shri, Smt., Chief Minister), so they
    are people; names after 'with' or 'and' may be anything ('Apple Pay'), so they only ever count in favour."""
    text = (text or "").replace("_", " ")
    out, seen = [], set()
    for rx, strong in ((HONORIFIC, True), (ALONGSIDE, False)):
        for m in rx.finditer(text):
            w = [x for x in re.findall(r"[a-z]{3,}", m.group(1).lower()) if x not in STOP and x not in ("prime", "minister")]
            name = " ".join(w)
            if w and name not in seen:
                seen.add(name)
                out.append((m.start(), name, strong))
    return [(n, st) for _, n, st in sorted(out)]


PORTRAIT = re.compile(r"^((?:[A-Z][a-z]+\.?\s){1,3}[A-Z][a-z]+)((?:\s+(?:[A-Z]{2,6}|\(?\w*crop\w*\)?|\(?\d{1,4}\)?|"
                      r"MP|MLA|IAS|IPS|in \d{4}))*)\s*$")
PLACEISH = set("""city town village district fort palace temple mandir masjid church river ghat lake dam bhavan bhawan
sabha house station airport road bridge market chowk gate tomb hill hills park stadium college university hospital
court building office tower nagar pur ganj ashram soudha mahal kund falls valley sanctuary""".split())


def portrait_of(file_name):
    """The person a portrait-style file name is of: 'Raj Kumar Singh JDU (cropped).jpg' -> 'raj kumar singh'.
    A crop of a group photo keeps the group's description, so the file name is the only true account of who is
    in it. None when the name is not just a person's name (a place, an event, a sentence)."""
    stem = re.sub(r"\.(jpe?g)$", "", file_name.replace("_", " "), flags=re.I).strip()
    m = PORTRAIT.match(stem)
    if not m:
        return None
    w = m.group(1).lower().split()
    if set(w) & PLACEISH or set(w) & STOP:
        return None
    return " ".join(x.strip(".") for x in w)


def norm(text):
    return " " + " ".join(re.findall(r"[a-z]+", (text or "").lower().replace("_", " "))) + " "


def phrase_in(phrase, text_n):
    """Whether a name appears as written (its words together, in order) in normed text: 'Mohan Yadav' is in
    'Dr. Mohan Yadav with...' but not in 'Krishna Mohan Adhikari ... Ramdular Yadav'."""
    return norm(phrase) in text_n


def in_story(name, story_w):
    """Whether a named person is someone the story is about: two of their names, or their only name."""
    w = name.split()
    return sum(x in story_w for x in w) >= min(2, len(w))


def pick(d, used, avoid=()):
    """Best candidate for draft d: (file name, meta, caption, crop) or None. d needs region, headline, photo."""
    region = d.get("region") or "national"
    story = (d.get("headline") or "") + " " + (d.get("dek") or "")
    head_w, story_w = words(d.get("headline")), words(story)
    body = d.get("body") or []
    full_w = story_w | words(" ".join(body) if isinstance(body, list) else str(body))
    queries = d["photo"].get("queries", [])
    people = [q["person"] for q in queries if isinstance(q, dict) and q.get("person")]
    person_w = set().union(*[words(p) for p in people]) if people else set()
    jobs = []  # (query, caption, required words, kind)
    for q in queries:
        if isinstance(q, dict) and q.get("q"):
            jobs.append((q["q"], q.get("caption"), words(q["q"]), "q"))
        elif isinstance(q, str) and q.strip():
            jobs.append((q, None, words(q), "q"))
    for p in people:
        cap = next((q.get("caption") for q in queries if isinstance(q, dict) and q.get("person") == p), None)
        jobs.append((p, cap, words(p), "person"))
    for q in headline_queries(d.get("headline") or "", region):
        jobs.append((q, None, words(q), "auto"))
    head_names = [p for p in headline_queries(d.get("headline") or "", "national") if len(words(p)) >= 2]
    for p in head_names:  # a person the headline names, at any recent event, beats a generic landmark
        if not any(norm(p) == norm(x) for x in people):
            jobs.append((p, None, words(p), "name"))
    region_w = words((U.BY_KEY.get(region) or ["", ""])[1]) | {"india", "indian"}
    anchor = anchors(d.get("headline") or "", region)
    best = None
    seen = {Used.key(x) for x in avoid if x}
    for q, cap, need, kind in jobs:
        for rank, c in enumerate(search(q)):
            name = c["file"]
            if Used.key(name) in seen:
                continue
            text_w = words(name + " " + c["desc"])
            text_n = norm(name + " . " + c["desc"])
            if need and not need <= text_w:
                continue  # every word of the query must describe the photo
            if kind in ("person", "name") and not phrase_in(q, text_n):
                continue  # the person's name as written, not its words scattered over other people's names
            if not any(a <= text_w for a in anchor) and kind not in ("person", "name"):
                continue  # not this state's or story's place or person
            if ABROAD.search(name + " " + c["desc"][:200]) and not ABROAD.search(story):
                continue
            names = named_people(name + " . " + c["desc"][:300])
            who = [in_story(n, full_w | person_w) for n, _ in names]
            strong = [ok for (n, st), ok in zip(names, who) if st]
            sitter = portrait_of(name)
            if sitter and not (kind == "q" and need <= words(sitter)) and not in_story(sitter, full_w | person_w) and not any(norm(h) in norm(sitter) for h in head_names):
                continue  # a portrait (or a crop) of someone else, whatever its copied description says
            if strong and not any(who) and not any(phrase_in(h, text_n) for h in head_names):
                continue  # a photo of other people (another CM, a past President), not this story's
            if kind == "name" and not any(strong):
                continue  # only a photo that names this person as a person (Shri ..., Chief Minister ...)
            event = len((story_w - person_w - region_w) & text_w) + len((head_w - person_w - region_w) & text_w)
            if kind not in ("person", "name") and event < 2:
                continue  # a headline phrase alone is not enough
            if kind == "auto" and not (story_w - person_w - region_w - need - GENERIC) & text_w:
                continue  # the photo must match something in the story besides the searched name
                          # (stops a namesake, or any old photo of the town, from winning)
            score = 2 * event + (3 if kind == "q" else 1) + len(person_w & text_w) * 0.5
            if kind == "q" and not (story_w - person_w - region_w - need) & text_w:
                score -= 6  # only the searched place matches (a village well in the town the story names):
                            # a photo of the story's people or event should win over it
            year = c["date"][:4]
            score += 1.5 if year >= "2023" else 0.5 if year >= "2019" else -1.5 if year[:1] in ("1", "2") else 0
                     # an old photo shows people in jobs they no longer hold
            if names:  # the story's own people in the photo, the first-named (the main person) most of all
                score += 2 * sum(who) + (-5 if strong and not strong[0] and not who[0] else 0)
            score -= rank * 0.15 + used.penalty(name, region)
            if not best or score > best[0]:
                crop = "center 25%" if kind in ("person", "name") and event == 0 else ""
                caption = cap if cap and kind != "auto" else caption_from(c)
                best = (score, name, c["meta"], caption, crop)
    if best and best[0] > -4:
        U.log(f"  photo pick {best[1]} (score {best[0]:.1f})")
        return best[1:]
    return None


def caption_from(c):
    """A short factual caption from the photo's Commons description, labelled as a file photo."""
    t = re.sub(r"\s+", " ", c["desc"] or "").strip()
    t = re.split(r"(?<=[a-z0-9\)]{4})\.\s|(?<=\d)\.\s", t)[0].strip().rstrip(".")
    if not t or len(t) < 12 or not re.search(r"[A-Za-z]{3}", t) or re.search(r"[ऀ-෿]", t):
        t = re.sub(r"\.(jpe?g)$", "", c["file"], flags=re.I).replace("_", " ")
        t = re.sub(r"\s*\(\d+\)$|\s+\d+$", "", t)
    if len(t) > 170:
        t = t[:170].rsplit(" ", 1)[0] + "…"
    year = c["date"][:4]
    when = f" ({year})" if year.isdigit() and year not in t else ""
    return f"{t}{when}. File photo."

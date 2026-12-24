"""Publish story drafts written by Claude in a chat (no API key needed).

Drafts are JSON files in inbox/: either one story object or a list of them, in this shape:
  {"region": "national" or a state key from pipeline/states.py,
   "section": one of update.SECTION_KEYS (politics, india, world, business, sports, entertainment, tech, health,
              education); default politics,
   "category": for politics one of update.CATEGORIES, otherwise a short label (Cricket, Markets, Films...),
   "importance": 1-5,
   "headline": "...", "dek": "...", "body": ["paragraph", ...],
   "sources": [{"name": "Outlet: page title", "url": "https://..."}],   # kept for checking only: never name an
                                                                         # outlet in the text (python3 pipeline/outlets.py <file>)
   "photo": {"file": "Exact Wikimedia Commons file name.jpg" or "", "queries": [{"person": "Full name as on Wikipedia", "caption": "..."},
             "Search words" or {"q": "...", "caption": "..."}, ...],   # person entries are tried first: the photo on
                                                                         # that person's Wikipedia page (best for people)
             "pair": ["left file.jpg", "right file.jpg"],   # optional: two photos side by side, for two people who have
                                                            # no free photo together (the runner does this by itself
                                                            # when the headline names two leaders in photo_bank.json)
             "caption": "...", "crop": ""},   # if file is missing or not free, the first query whose
                                              # top free result has every query word in its file name wins
   # A photo the editor sent: push it to inbox/uploads/ and give "photo": {"upload": "name.jpg", "caption": "...",
   # "credit": "who supplied it"} instead of file and queries (the same keys work in inbox/photos.json).
   "illustration": {"kind": "parliament|dome|rally|ballot|alliance|protest|chart", "hue": 0-359},
   "hindi": {"headline": "...", "dek": "...", "body": [...]},        # every story (Hindi is the site's default);
                                                                     # simple, conversational Hindi: see HINDI_STYLE.md
   "translation": {"headline": "...", "dek": "...", "body": [...]}   # non-Hindi states only: the state's language
  }
Archive drafts (stories about past events, labelled as compiled later) go in inbox/timeline/: see timeline.py.
inbox/briefs.json, if present, replaces the "In brief" list:
  [["National" or state name, "one sentence in English", "the same in Hindi"], ...]

The photo's licence and author are checked against Commons here (on the GitHub runner), and the photo
is downloaded; a photo that is not freely licensed is dropped and the illustration is used instead.
Run from the repository root: python pipeline/publish_inbox.py
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import update as U  # noqa: E402
import timeline  # noqa: E402
import photos  # noqa: E402
import horoscope  # noqa: E402
import outlets  # noqa: E402

INBOX = os.path.join(U.ROOT, "inbox")


def find_photo(query, region="national"):
    """The least-used freely licensed Commons photo whose file name contains every word of the query."""
    words = [w.lower() for w in query.split()]
    hits = [c for c in photos.search(query) if all(w in c["file"].lower() for w in words)]
    if not hits:
        return None
    best = min(enumerate(hits), key=lambda ic: used().penalty(ic[1]["file"], region) + ic[0] * 0.1)[1]
    return best["file"], best["meta"]


_used = None


def used():
    """Photos already on the site (built once per run, updated as photos are picked)."""
    global _used
    if _used is None:
        _used = photos.Used()
    return _used


# Fallback photos when a draft's own queries find nothing: a well-known building or place in the region.
FALLBACK = {
    "national": [("Glimpses of the new Parliament Building", "The Parliament building in New Delhi. File photo."), ("India Gate", "India Gate, New Delhi. File photo.")],
    "uttar-pradesh": [("Vidhan Bhavan Lucknow", "Vidhan Bhavan, Lucknow. File photo."), ("Lucknow", "Lucknow. File photo.")],
    "bihar": [("Bihar Vidhan Sabha", "The Bihar Vidhan Sabha, Patna. File photo."), ("Golghar Patna", "Golghar, Patna. File photo.")],
    "madhya-pradesh": [("Vidhan Bhavan Bhopal", "Vidhan Bhavan, Bhopal. File photo."), ("Bhopal Upper Lake", "The Upper Lake, Bhopal. File photo.")],
    "chhattisgarh": [("Raipur Chhattisgarh", "Raipur, Chhattisgarh. File photo."), ("Chitrakote Falls", "Chitrakote Falls, Bastar. File photo.")],
    "delhi": [("India Gate", "India Gate, New Delhi. File photo."), ("Delhi Secretariat", "Delhi Secretariat. File photo.")],
    "himachal-pradesh": [("Shimla Ridge", "The Ridge, Shimla. File photo."), ("Shimla", "Shimla. File photo.")],
    "uttarakhand": [("Dehradun", "Dehradun. File photo."), ("Har Ki Pauri Haridwar", "Har Ki Pauri, Haridwar. File photo.")],
    "punjab": [("Palace of Assembly Chandigarh", "The Palace of Assembly, Chandigarh. File photo."), ("Golden Temple Amritsar", "The Golden Temple, Amritsar. File photo.")],
    "haryana": [("Palace of Assembly Chandigarh", "The Palace of Assembly, Chandigarh. File photo."), ("Gurugram skyline", "Gurugram. File photo.")],
    "rajasthan": [("Rajasthan Vidhan Sabha", "The Rajasthan Vidhan Sabha, Jaipur. File photo."), ("Hawa Mahal", "Hawa Mahal, Jaipur. File photo.")],
    "jharkhand": [("Jharkhand Vidhan Sabha", "The Jharkhand Vidhan Sabha, Ranchi. File photo."), ("Ranchi", "Ranchi. File photo.")],
    "maharashtra": [("Vidhan Bhavan Mumbai", "Vidhan Bhavan, Mumbai. File photo."), ("Mantralaya Mumbai", "Mantralaya, Mumbai. File photo.")],
    "karnataka": [("Vidhana Soudha", "Vidhana Soudha, Bengaluru. File photo.")],
    "tamil-nadu": [("Fort St. George Chennai", "Fort St. George, Chennai. File photo.")],
    "kerala": [("Niyamasabha Thiruvananthapuram", "The Kerala Niyamasabha, Thiruvananthapuram. File photo.")],
    "west-bengal": [("Writers Building Kolkata", "Writers' Building, Kolkata. File photo."), ("Howrah Bridge", "Howrah Bridge, Kolkata. File photo.")],
    "telangana": [("Charminar", "Charminar, Hyderabad. File photo.")],
    "odisha": [("Odisha Legislative Assembly", "The Odisha Legislative Assembly, Bhubaneswar. File photo.")],
    "gujarat": [("Gandhinagar", "Gandhinagar. File photo.")],
    "assam": [("Guwahati", "Guwahati. File photo.")],
}


def from_bank(d, avoid=()):
    """{file: meta} for a checked photo (photo_bank.json) of a person the draft's queries name, or {}."""
    for q in d["photo"].get("queries", []):
        who = re.sub(r"\s*\(.*\)$", "", q.get("person") or "") if isinstance(q, dict) else ""
        for r in photos.bank_options(who, used(), d, avoid)[:2]:
            meta = U.commons_file(r["file"])
            if meta:
                d["photo"].update(file=r["file"], caption=r["caption"], crop="")
                U.log(f"  bank photo of {who}: {r['file']}")
                return {r["file"]: meta}
    return {}


def both_leaders(d):
    """{file: meta} when the picture should show the two leaders in the headline: one file of them together, or two
    files that update.save_photo puts side by side ("pair" in the draft names the two files itself). {} otherwise."""
    p = d["photo"]
    if p.get("pair"):
        rows = [photos.bank_row(f) or {"file": f} for f in p["pair"]]
    else:
        rows = photos.together(d, used())
    metas = [U.commons_file(r["file"]) for r in rows or []]
    if not metas or None in metas:
        p.pop("pair", None)
        return {}
    if len(rows) == 1:
        p.update(file=rows[0]["file"], caption=rows[0]["caption"], crop="")
        U.log(f"  photo of both leaders in the headline: {p['file']}")
        return {p["file"]: metas[0]}
    if not p.get("pair") or not p.get("caption"):
        p["caption"] = "{} (left) and {} (right). Two separate file photos.".format(*[photos.bank_subject(r["file"]) for r in rows])
    p.update(pair=[r["file"] for r in rows], faces=[r.get("face", "only") for r in rows], crop="",
             file=rows[0]["file"], alone=rows[0].get("caption") or p["caption"])
    U.log("  two leaders in the headline, side by side: " + " | ".join(p["pair"]))
    return {r["file"]: m for r, m in zip(rows, metas)}


def photo_for(d, avoid=(), exact=False):
    """Check the draft's photo on Commons, or find one for the event (see photos.py). Returns {file name: meta} or {}.
    d: a draft (region, headline, dek, photo). avoid: file names not to use (e.g. the photo being replaced).
    exact: keep the named file even when other stories use it (inbox/photos.json, chosen by hand)."""
    if d["photo"].get("upload"):
        return {}  # a supplied photo: update.save_photo reads it from inbox/uploads/
    cache, region = {}, d.get("region", "national")
    if d["photo"].get("pair") or not exact:
        cache = both_leaders(d)
    if cache:
        used().add("|".join(cache), region)
        return cache
    if d["photo"].get("file") and not exact:
        other = photos.fresher(d, used())
        meta = U.commons_file(other["file"]) if other else None
        if meta:
            U.log(f"  {d['photo']['file']} is already on the site or shows someone else, using {other['file']}")
            d["photo"].update(file=other["file"], caption=other["caption"], crop="")
            cache[other["file"]] = meta
        elif used().count(d["photo"]["file"]) >= 3:
            U.log(f"  ~ repeated photo ({used().count(d['photo']['file'])} stories): {d['photo']['file']}")
    if d["photo"].get("file") and not cache:
        meta = U.commons_file(d["photo"]["file"])
        if meta:
            cache[d["photo"]["file"]] = meta
        else:
            U.log("  photo not usable (missing or not freely licensed):", d["photo"]["file"])
    first = (d["photo"].get("queries") or [None])[0]
    if not cache and isinstance(first, dict) and first.get("person"):
        cache = from_bank(d, avoid)  # a story about a person: a checked photo beats a search
    if not cache:
        # Event-specific search: the draft's queries plus names from the headline, scored against the story,
        # with photos already used elsewhere on the site pushed down.
        found = photos.pick(d, used(), avoid)
        if found:
            name, meta, cap, crop = found
            d["photo"]["file"], d["photo"]["caption"], d["photo"]["crop"] = name, cap, crop
            cache[name] = meta
    if not cache:
        cache = from_bank(d, avoid)
    if not cache:
        # The photo on the person's Wikipedia page, unless this state's stories already use it
        for q in d["photo"].get("queries", []):
            if isinstance(q, dict) and q.get("person"):
                f = U.person_photo(q["person"])
                if not f or f in avoid or used().region[region][photos.Used.key(f)] >= 2:
                    continue
                meta = U.commons_file(f)
                if meta:
                    d["photo"]["file"], d["photo"]["caption"] = f, q.get("caption") or d["photo"].get("caption", "")
                    d["photo"]["crop"] = d["photo"].get("crop") or "center 25%"
                    cache[f] = meta
                    U.log(f"  person photo for '{q['person']}': {f}")
                    break
    if not cache:
        options = FALLBACK.get(region, []) + (FALLBACK["national"] if region != "national" else [])
        for q, cap in options:
            found = find_photo(q, region)
            if found and found[0] not in avoid:
                name, meta = found
                d["photo"]["file"], d["photo"]["caption"], d["photo"]["crop"] = name, cap, ""
                cache[name] = meta
                U.log(f"  fallback photo for '{q}': {name}")
                break
    if cache:
        used().add(d["photo"]["file"], region)
    return cache


def drop_uploads(names):
    """Remove supplied photos from inbox/uploads/ once a story has its copy in site/img/."""
    for name in names:
        path = os.path.join(INBOX, "uploads", name)
        if os.path.exists(path):
            os.remove(path)


def fix_photos(stories):
    """inbox/photos.json: {"story-id": {"queries": [...], "file": "", "pair": [], "caption": "", "crop": ""}, ...}
    finds a new photo for a published story (to fill a missing one or replace a poor one)."""
    f = os.path.join(INBOX, "photos.json")
    if not os.path.exists(f):
        return
    fixes = json.load(open(f, encoding="utf-8"))
    arc = timeline.load_all()
    left = {f: json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(U.DATA, "archive", "*.json"))}
    by_id = {s["id"]: s for s in arc}
    by_id.update({s["id"]: s for items in left.values() for s in items})  # stories that have left the front page
    by_id.update({s["id"]: s for s in stories})
    spent = set()
    for sid, ph in fixes.items():
        s = by_id.get(sid)
        if not s:
            U.log("  ! photo fix: no story", sid)
            continue
        region = s.get("st") or "national"
        d = {"region": region, "headline": s["h"], "dek": s.get("d", ""), "body": s.get("b", []),
             "photo": {"file": ph.get("file", ""), "queries": ph.get("queries", []),
                       "caption": ph.get("caption", ""), "crop": ph.get("crop", ""),
                       "upload": ph.get("upload", ""), "credit": ph.get("credit", ""), "pair": ph.get("pair", [])}}
        old = s["ph"][4].replace("_", " ") if s.get("ph") else None
        if old:
            used().remove(old, region)  # replacing it: don't count the story's own photo against the new one
        cache = photo_for(d, avoid=tuple(old.split("|")) if old and not ph.get("file") else (), exact=bool(ph.get("file")) or bool(ph.get("pair")))
        new = U.save_photo(sid, d, cache)
        if new:
            s["ph"] = new
            U.log(f"  photo fixed for {sid}: {ph.get('upload') or d['photo']['file']}")
            if ph.get("upload"):
                spent.add(os.path.basename(ph["upload"]))
        else:
            if old:
                used().add(old, region)
            U.log(f"  ! photo fix found nothing for {sid}")
    if any(k in {s["id"] for s in arc} for k in fixes):
        timeline.save_all(arc)
    for path, items in left.items():
        if any(s["id"] in fixes for s in items):
            U.save(os.path.relpath(path, U.DATA), items)
    drop_uploads(spent)
    os.remove(f)


FOCUS_VERSION = 1  # raise to recompute every published photo's crop after changing focus.py


def refocus(stories, state):
    """Once per FOCUS_VERSION: recompute every published photo's crop with face detection (focus.py), so the
    pictures show faces, not bodies. Photos without a face keep their crop. New photos get theirs in save_photo."""
    if state.get("focus_version") == FOCUS_VERSION:
        return
    import focus
    arc = timeline.load_all()
    changed = 0
    for s in list(stories) + arc:
        path = os.path.join(U.SITE, "img", s["id"] + ".jpg")
        if not s.get("ph") or not os.path.exists(path):
            continue
        old = s["ph"][5] if len(s["ph"]) > 5 else ""
        new = focus.focus(path, old)
        if new != old:
            s["ph"] = (s["ph"] + [""] * 6)[:5] + [new] + s["ph"][6:]
            changed += 1
    timeline.save_all(arc)
    state["focus_version"] = FOCUS_VERSION
    U.log(f"  refocused {changed} photos on faces")


def main():
    files = sorted(f for f in glob.glob(os.path.join(INBOX, "*.json")) if not os.path.basename(f).startswith(("briefs.", "photos.", "horoscope-")))
    bfile = os.path.join(INBOX, "briefs.json")
    if not files and not os.path.exists(bfile) and not glob.glob(os.path.join(timeline.INBOX, "*.json")):
        U.log("Inbox is empty: rebuilding the site from data/")
    stories, briefs = U.load("stories.json", []), U.load("briefs.json", [])
    state = U.load("state.json", {})
    taken = {s["id"] for s in stories}
    recent_heads = {s["h"].strip() for s in stories}  # never publish the same draft twice
    added, errors = [], []
    for f in files:
        drafts = json.load(open(f, encoding="utf-8"))
        for d in drafts if isinstance(drafts, list) else [drafts]:
            try:
                if d.get("headline", "").strip() in recent_heads:
                    U.log("  = already published, skipped:", d["headline"][:70])
                    continue
                if d["region"] not in U.REGIONS:
                    raise ValueError(f"unknown region {d['region']}")
                d.setdefault("photo", {"file": "", "caption": "", "crop": ""})
                d.setdefault("illustration", {"kind": "parliament", "hue": 28})
                cache = photo_for(d)
                pick = {"region": d["region"], "section": d.get("section", "politics"), "category": d.get("category", "Government"),
                        "importance": int(d.get("importance", 3))}
                story = U.to_story(d, pick, cache, taken)
                for found, sentence in outlets.problems(d):
                    U.log(f"  ~ names {', '.join(found)}: {sentence[:120]}")
                taken.add(story["id"])
                stories.insert(0, story)
                added.append(story["id"])
                if d["photo"].get("upload") and "ph" in story:
                    drop_uploads([os.path.basename(d["photo"]["upload"])])
                U.log(f"  + {story['id']} ({'photo' if 'ph' in story else 'illustration'}, "
                      f"{'Hindi' if 'hi' in story else 'NO HINDI'}{', +' + story['st'] if 'tr' in story else ''})")
            except Exception as e:
                errors.append(f"{os.path.basename(f)}: {d.get('headline', '?')[:60]}: {e}")
                U.log("  ! skipped:", errors[-1])
        os.remove(f)
    fix_photos(stories)
    refocus(stories, state)
    arc_added, arc_errors = timeline.publish(taken, photo_for)
    errors += arc_errors
    horo_errors = horoscope.ingest(U.log)  # inbox/horoscope-*.json: see HOROSCOPE.md
    errors += horo_errors
    if os.path.exists(bfile):
        briefs = json.load(open(bfile, encoding="utf-8"))[:U.config.MAX_BRIEFS]
        os.remove(bfile)
    if files or arc_added or arc_errors or horo_errors:
        run = {"at": U.NOW.isoformat(timespec="seconds"), "mode": "manual", "written": added, "archive": arc_added,
               "errors": errors, "cost": 0.0}
        state["runs"] = (state.get("runs", []) + [run])[-200:]
    stories.sort(key=lambda s: s["ts"], reverse=True)
    stories = U.prune(stories)
    U.set_lead(stories)
    U.save("stories.json", stories)
    U.save("briefs.json", briefs)
    U.save("state.json", state)
    U.build_site(stories, briefs)
    U.log(f"Published {len(added)} stories and {len(arc_added)} archive stories, {len(errors)} skipped")


if __name__ == "__main__":
    main()

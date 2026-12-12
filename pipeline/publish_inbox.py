"""Publish story drafts written by Claude in a chat (no API key needed).

Drafts are JSON files in inbox/: either one story object or a list of them, in this shape:
  {"region": "national" or a state key from pipeline/states.py,
   "section": one of update.SECTION_KEYS (politics, india, world, business, sports, entertainment, tech, health,
              education); default politics,
   "category": for politics one of update.CATEGORIES, otherwise a short label (Cricket, Markets, Films...),
   "importance": 1-5,
   "headline": "...", "dek": "...", "body": ["paragraph", ...],
   "sources": [{"name": "Outlet: page title", "url": "https://..."}],
   "photo": {"file": "Exact Wikimedia Commons file name.jpg" or "", "queries": [{"person": "Full name as on Wikipedia", "caption": "..."},
             "Search words" or {"q": "...", "caption": "..."}, ...],   # person entries are tried first: the photo on
                                                                         # that person's Wikipedia page (best for people)
             "caption": "...", "crop": ""},   # if file is missing or not free, the first query whose
                                              # top free result has every query word in its file name wins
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
import sys

sys.path.insert(0, os.path.dirname(__file__))
import update as U  # noqa: E402
import timeline  # noqa: E402

INBOX = os.path.join(U.ROOT, "inbox")


def find_photo(query):
    """First freely licensed Commons photo whose file name contains every word of the query."""
    cache = {}
    U.commons_tool(cache)(query)
    words = [w.lower() for w in query.split()]
    for name, meta in cache.items():  # dict keeps Commons' relevance order
        if not name.lower().endswith((".jpg", ".jpeg")) or any(x in name.lower() for x in ("map", "constituenc", "locator")):
            continue  # photographs only: no maps, diagrams or drawings
        if all(w in name.lower() for w in words):
            return name, meta
    return None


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


def photo_for(d):
    """Check the draft's photo on Commons, or find one from its queries. Returns {file name: meta} or {}."""
    cache = {}
    if d["photo"].get("file"):
        meta = U.commons_file(d["photo"]["file"])
        if meta:
            cache[d["photo"]["file"]] = meta
        else:
            U.log("  photo not usable (missing or not freely licensed):", d["photo"]["file"])
    if not cache:
        # People first: the photo on the person's Wikipedia page, e.g. {"person": "Laljit Singh Bhullar", "caption": "..."}
        for q in d["photo"].get("queries", []):
            if isinstance(q, dict) and q.get("person"):
                f = U.person_photo(q["person"])
                meta = f and U.commons_file(f)
                if meta:
                    d["photo"]["file"], d["photo"]["caption"] = f, q.get("caption") or d["photo"].get("caption", "")
                    d["photo"]["crop"] = d["photo"].get("crop") or "center 25%"
                    cache[f] = meta
                    U.log(f"  person photo for '{q['person']}': {f}")
                    break
    if not cache:
        for q in d["photo"].get("queries", []):
            if isinstance(q, dict) and not q.get("q"):
                continue
            q, cap = (q["q"], q.get("caption")) if isinstance(q, dict) else (q, None)
            found = find_photo(q)
            if found:
                name, meta = found
                d["photo"]["file"] = name
                d["photo"]["caption"] = cap or d["photo"].get("caption", "")
                cache[name] = meta
                U.log(f"  photo for '{q}': {name}")
                break
    if not cache:
        for q, cap in FALLBACK.get(d.get("region", "national"), []) + (FALLBACK["national"] if d.get("region") == "national" else []):
            found = find_photo(q)
            if found:
                name, meta = found
                d["photo"]["file"], d["photo"]["caption"], d["photo"]["crop"] = name, cap, ""
                cache[name] = meta
                U.log(f"  fallback photo for '{q}': {name}")
                break
    return cache


def fix_photos(stories):
    """inbox/photos.json: {"story-id": {"queries": [...], "file": "", "caption": "", "crop": ""}, ...}
    finds a new photo for a published story (to fill a missing one or replace a poor one)."""
    f = os.path.join(INBOX, "photos.json")
    if not os.path.exists(f):
        return
    fixes = json.load(open(f, encoding="utf-8"))
    arc = timeline.load_all()
    by_id = {s["id"]: s for s in arc}
    by_id.update({s["id"]: s for s in stories})
    for sid, ph in fixes.items():
        s = by_id.get(sid)
        if not s:
            U.log("  ! photo fix: no story", sid)
            continue
        d = {"region": s.get("st") or "national", "photo": {"file": ph.get("file", ""), "queries": ph.get("queries", []),
             "caption": ph.get("caption", ""), "crop": ph.get("crop", "")}}
        cache = photo_for(d)
        new = U.save_photo(sid, d, cache)
        if new:
            s["ph"] = new
            U.log(f"  photo fixed for {sid}: {d['photo']['file']}")
        else:
            U.log(f"  ! photo fix found nothing for {sid}")
    if any(k in {s["id"] for s in arc} for k in fixes):
        timeline.save_all(arc)
    os.remove(f)


def main():
    files = sorted(f for f in glob.glob(os.path.join(INBOX, "*.json")) if not f.endswith(("briefs.json", "photos.json")))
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
                taken.add(story["id"])
                stories.insert(0, story)
                added.append(story["id"])
                U.log(f"  + {story['id']} ({'photo' if 'ph' in story else 'illustration'}, "
                      f"{'Hindi' if 'hi' in story else 'NO HINDI'}{', +' + story['st'] if 'tr' in story else ''})")
            except Exception as e:
                errors.append(f"{os.path.basename(f)}: {d.get('headline', '?')[:60]}: {e}")
                U.log("  ! skipped:", errors[-1])
        os.remove(f)
    fix_photos(stories)
    arc_added, arc_errors = timeline.publish(taken, photo_for)
    errors += arc_errors
    if os.path.exists(bfile):
        briefs = json.load(open(bfile, encoding="utf-8"))[:U.config.MAX_BRIEFS]
        os.remove(bfile)
    if files or arc_added or arc_errors:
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

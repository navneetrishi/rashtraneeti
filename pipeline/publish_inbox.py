"""Publish story drafts written by Claude in a chat (no API key needed).

Drafts are JSON files in inbox/: either one story object or a list of them, in this shape:
  {"region": "national" or a state key from pipeline/states.py,
   "section": one of update.SECTION_KEYS (politics, india, world, business, sports, entertainment, tech, health,
              education); default politics,
   "category": for politics one of update.CATEGORIES, otherwise a short label (Cricket, Markets, Films...),
   "importance": 1-5,
   "headline": "...", "dek": "...", "body": ["paragraph", ...],
   "sources": [{"name": "Outlet: page title", "url": "https://..."}],
   "photo": {"file": "Exact Wikimedia Commons file name.jpg" or "", "queries": ["Person Name" or {"q": "...", "caption": "..."}, ...],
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
        for q in d["photo"].get("queries", []):
            q, cap = (q["q"], q.get("caption")) if isinstance(q, dict) else (q, None)
            found = find_photo(q)
            if found:
                name, meta = found
                d["photo"]["file"] = name
                d["photo"]["caption"] = cap or d["photo"].get("caption", "")
                cache[name] = meta
                U.log(f"  photo for '{q}': {name}")
                break
    return cache


def main():
    files = sorted(f for f in glob.glob(os.path.join(INBOX, "*.json")) if not f.endswith("briefs.json"))
    bfile = os.path.join(INBOX, "briefs.json")
    if not files and not os.path.exists(bfile) and not glob.glob(os.path.join(timeline.INBOX, "*.json")):
        U.log("Inbox is empty: rebuilding the site from data/")
    stories, briefs = U.load("stories.json", []), U.load("briefs.json", [])
    state = U.load("state.json", {})
    taken = {s["id"] for s in stories}
    added, errors = [], []
    for f in files:
        drafts = json.load(open(f, encoding="utf-8"))
        for d in drafts if isinstance(drafts, list) else [drafts]:
            try:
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

"""Search Wikimedia Commons for a free photo of a specific event, and show which photos the site already uses.

Used by the scheduled refresh (REFRESH.md) to pick an event-specific photo before writing a draft:

  python3 pipeline/photo_search.py "Pushkar Singh Dhami Silkyara tunnel" "Silkyara tunnel rescue"
  python3 pipeline/photo_search.py --used uttarakhand      # photos already on Uttarakhand stories, most used first
  python3 pipeline/photo_search.py --bank                  # who and what photo_bank.json has photos of
  python3 pipeline/photo_search.py --bank "Rahul Gandhi"   # checked photos of one person or party, least used first
  python3 pipeline/photo_search.py --check inbox/*.json    # drafts whose photo is missing, repeated or shows the wrong person

For each query it prints up to 12 freely licensed photos (JPEG, at least 800 px wide), newest first within
Commons' relevance order, with the date taken, the description, and how many site stories already use it.
Put the chosen name in the draft as photo.file (exactly as printed); the publisher re-checks the licence.
"""
import collections
import glob
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://commons.wikimedia.org/w/api.php?"
LICENCE_OK = r"(?i)^(cc0|cc[ -]by|public domain|pd|godl|attribution)"
SKIP = ("map", "constituenc", "locator", "logo", "flag", "emblem", "seal of", "coat of arms", "signature")


def all_stories():
    out = []
    for f in [os.path.join(ROOT, "data", "stories.json")] + sorted(
            glob.glob(os.path.join(ROOT, "data", "archive", "*.json")) + glob.glob(os.path.join(ROOT, "data", "timeline", "*.json"))):
        try:
            out += json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return out


def used_counts(region=None):
    """{Commons file name with spaces: number of stories using it}, optionally only for one region."""
    c = collections.Counter()
    for s in all_stories():
        if region and (s.get("st") or "national") != region:
            continue
        if s.get("ph"):
            c.update(s["ph"][4].replace("_", " ").split("|"))  # "a.jpg|b.jpg": two photos side by side
    return c


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "NewswalasPhotoSearch/1.0 (news photo licence check)"})
    return urllib.request.urlopen(req, timeout=30).read()


def search(query, limit=30):
    """Freely licensed Commons photos for a query: list of dicts in Commons' relevance order."""
    params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": "6",
              "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": str(limit), "prop": "imageinfo",
              "iiprop": "url|extmetadata|size", "iiurlwidth": "1280"}
    data = json.loads(get(API + urllib.parse.urlencode(params)))
    out = []
    for p in sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata", {})
        v = lambda k: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(md.get(k, {}).get("value", "")))).strip()
        name = p["title"].split(":", 1)[1]
        lic = v("LicenseShortName")
        if not name.lower().endswith((".jpg", ".jpeg")) or any(x in name.lower() for x in SKIP):
            continue
        if md.get("NonFree", {}).get("value") == "true" or not re.match(LICENCE_OK, lic):
            continue
        if ii.get("width", 0) < 800 or not ii.get("thumburl"):
            continue
        out.append({"file": name, "date": v("DateTimeOriginal")[:10], "licence": lic,
                    "size": f"{ii['width']}x{ii['height']}", "description": v("ImageDescription")[:220],
                    "author": v("Artist")[:80]})
    return out


def show_bank(subjects, used):
    bank = json.load(open(os.path.join(ROOT, "pipeline", "photo_bank.json"), encoding="utf-8"))
    if not subjects:
        for who, rows in bank.items():
            print(f"{len(rows):4} photos, {sum(not used[r['file'].replace('_', ' ')] for r in rows)} unused  {who}")
    for who in subjects:
        print(f"\n== {who}")
        for r in sorted(bank.get(who, []), key=lambda r: used[r["file"].replace("_", " ")]):
            print(f"   [used x{used[r['file'].replace('_', ' ')]}] {r['file']}\n        {r['caption']}")


def check(files, used):
    """Print a line for each draft whose photo needs another look before it is pushed."""
    import photos
    counts = photos.Used()
    here = collections.Counter()
    for f in files:
        drafts = json.load(open(f, encoding="utf-8"))
        for d in drafts if isinstance(drafts, list) else [drafts]:
            if not isinstance(d, dict) or not d.get("headline"):
                continue  # briefs.json and photos.json
            if (d.get("photo") or {}).get("upload"):
                continue  # a photo the editor sent
            name = ((d.get("photo") or {}).get("file") or "").replace("_", " ")
            here[name] += 1
            why = "no exact file named" if not name else f"already on {used[name]} stories" if used[name] else \
                "twice in these drafts" if here[name] > 1 else ""
            lead, row = photos.headline_people(d), photos.bank_row(name) if name else None
            seen = " ".join([name, (d.get("photo") or {}).get("caption") or "", *((row or {}).get("with", []))])
            two = photos.together({**d, "photo": d.get("photo") or {}}, counts)
            other = photos.outsiders(row, d) if row else []
            if two:
                print(f"  (the publisher will show {' and '.join(lead[:2])} together)\n    {d['headline'][:110]}")
                continue
            if other:
                why = f"shows {', '.join(other)}, who is not in the story"
            elif not why and lead and not any(photos.person_at(p, seen.replace("_", " "), p) is not None for p in lead):
                why = f"headline is about {' and '.join(lead[:2])}, the photo does not show them (fine only if it shows the place of the event)"
            if why:
                print(f"- {why}: {name or '(none)'}\n    {d['headline'][:110]}")


def main(argv):
    if not argv:
        print(__doc__)
        return
    if argv[0] == "--used":
        for name, n in used_counts(argv[1] if len(argv) > 1 else None).most_common(40):
            print(f"{n:4}  {name}")
        return
    used = used_counts()
    if argv[0] == "--bank":
        show_bank(argv[1:], used)
        return
    if argv[0] == "--check":
        check(argv[1:], used)
        return
    for q in argv:
        print(f"\n== {q}")
        try:
            res = search(q)
        except Exception as e:  # network or rate limit: the publisher's own query search still works
            print("   search failed:", e)
            continue
        if not res:
            print("   nothing free found; try other words (event, place, institution, year)")
        for r in res[:12]:
            tag = f"USED x{used[r['file']]}" if used[r["file"]] else "new"
            print(f"   [{tag}] {r['file']}\n        {r['date']} {r['size']} {r['licence']} | {r['description'][:160]}")


if __name__ == "__main__":
    main(sys.argv[1:])

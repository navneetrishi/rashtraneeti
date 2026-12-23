"""Find event-specific replacements for photos that many stories share (dry run: nothing is downloaded or changed).

  python pipeline/rephoto.py [min_uses] [out.json]

A photo used by min_uses or more stories (default 3) is kept on one story and replaced on the others.
For each such story it prints the photo photos.pick() would choose now, with a caption, so a person or a
Claude thread can review the list and then apply it with inbox/photos.json ({"story-id": {"file", "caption", "crop"}}).
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import photos  # noqa: E402
import update as U  # noqa: E402

# People whose Wikipedia portrait was reused most: searched as a person query so photos of them at events qualify.
PEOPLE = {"dhami": "Pushkar Singh Dhami", "vishnu_deo_sai": "Vishnu Deo Sai", "yogi_adityanath": "Yogi Adityanath",
          "mohan_yadav": "Mohan Yadav", "narendra_modi": "Narendra Modi", "amit_shah": "Amit Shah",
          "bhupesh_baghel": "Bhupesh Baghel", "nayab_singh_saini": "Nayab Singh Saini",
          "bhajan_lal_sharma": "Bhajan Lal Sharma", "rahul_gandhi": "Rahul Gandhi", "kharge": "Mallikarjun Kharge"}


def candidates(queries_by_story, out_file):
    """For hand-written queries {"story-id": ["query", ...]}: every free photo found, with how often the site uses it."""
    used = photos.Used()
    out = {}
    for sid, qs in queries_by_story.items():
        seen, rows = set(), []
        for q in qs:
            for c in photos.search(q)[:8]:
                if c["file"] in seen:
                    continue
                seen.add(c["file"])
                rows.append({"q": q, "file": c["file"], "date": c["date"], "desc": c["desc"][:200],
                             "used": used.all[photos.Used.key(c["file"])]})
        out[sid] = rows
    json.dump(out, open(out_file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def bank(queries_by_key, out_file, preview=0, extra=()):
    """For {"key": ["query", ...]}: every free photo found (up to 50 a query) with a preview address, to look at
    the pictures before adding them to photo_bank.json. A query may use Commons' own search words, for example
    deepcat:"Rahul Gandhi" for everything filed under a person."""
    used = photos.Used()
    out = {}
    for key, qs in queries_by_key.items():
        rows = {}
        for q in qs:
            time.sleep(4)  # Commons limits quick runs of searches
            for c in photos.search(q, 50):
                rows.setdefault(c["file"], {"file": c["file"], "date": c["date"], "desc": c["desc"][:220],
                                            "url": c["meta"]["url"], "used": used.all[photos.Used.key(c["file"])]})
        out[key] = list(rows.values())
        print(f"{key}: {len(rows)}", file=sys.stderr)
    json.dump(out, open(out_file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if preview:  # sheets of the first few of each key, numbered in this order
        rows = [{"key": key, **r} for key, found in out.items() for r in found[:preview]] + list(extra)
        json.dump(rows, open(os.path.join(os.path.dirname(out_file), "preview.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        sheets(rows, os.path.dirname(out_file))


def sheets(rows, out_dir, per=40):
    """Contact sheets (numbered small previews) of chosen photos, to look at before using them.
    rows: [{"file", "url"}, ...] as bank() lists them."""
    import io
    from PIL import Image, ImageDraw
    w, h, cols = 300, 230, 8
    for n in range(0, len(rows), per):
        part = rows[n:n + per]
        sheet = Image.new("RGB", (w * cols, h * ((len(part) + cols - 1) // cols)), "white")
        draw = ImageDraw.Draw(sheet)
        for i, r in enumerate(part):
            x, y = i % cols * w, i // cols * h
            draw.text((x + 4, y + 2), str(n + i), fill="red")
            try:
                time.sleep(0.4)
                im = Image.open(io.BytesIO(U.http_get(re.sub(r"/\d+px-", "/330px-", r["url"]), 60))).convert("RGB")
                im.thumbnail((w - 6, h - 18))
                sheet.paste(im, (x + 3, y + 15))
            except Exception as e:
                print("preview failed", n + i, r["file"], e, file=sys.stderr)
        sheet.save(os.path.join(out_dir, f"sheet-{n // per:02}.jpg"), quality=80)


def main(min_uses=3, out_file="photo-review/picks.json"):
    stories = photos.all_stories()
    used = photos.Used(stories)
    seen, out = set(), []
    for s in stories:  # newest edition first, then the archive month by month
        if not s.get("ph"):
            continue
        old, region = photos.Used.key(s["ph"][4]), s.get("st") or "national"
        if used.all[old] < min_uses:
            continue
        if old not in seen:  # the first story keeps it
            seen.add(old)
            continue
        person = next((p for k, p in PEOPLE.items() if k in old.lower().replace(" ", "_")), None)
        d = {"region": region, "headline": s["h"], "dek": s.get("d", ""),
             "photo": {"queries": [{"person": person}] if person else []}}
        used.remove(old, region)
        found = photos.pick(d, used, avoid=(old,))
        if found:
            name, _meta, cap, crop = found
            used.add(name, region)
        else:
            used.add(old, region)
        out.append({"id": s["id"], "region": region, "h": s["h"], "old": old,
                    "new": found[0] if found else None, "caption": found[2] if found else None,
                    "crop": found[3] if found else None})
        print(f"{s['id'][:40]:40} -> {found[0] if found else 'NOTHING'}", file=sys.stderr)
    json.dump(out, open(out_file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    req = os.path.join(U.ROOT, "photo-review", "request.json")
    if os.path.exists(req) and json.load(open(req)).get("sheets"):
        sheets(json.load(open(req))["sheets"], os.path.join(U.ROOT, "photo-review"))
        if not json.load(open(req)).get("bank"):
            sys.exit()
    if os.path.exists(req) and json.load(open(req)).get("bank"):
        bank(json.load(open(req))["bank"], os.path.join(U.ROOT, "photo-review", "picks.json"), json.load(open(req)).get("preview", 0),
             json.load(open(req)).get("extra", []))
        sys.exit()
    if os.path.exists(req) and json.load(open(req)).get("stories"):
        candidates(json.load(open(req))["stories"], os.path.join(U.ROOT, "photo-review", "picks.json"))
        sys.exit()
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3, *sys.argv[2:3])

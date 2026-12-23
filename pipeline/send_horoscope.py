"""Email today's rashifal to subscribers through Brevo. Run each morning by .github/workflows/horoscope-email.yml.

Subscribers live only in Brevo. The sign-up form on the site puts each confirmed subscriber in the list "Rashifal
subscribers" with two attributes: RASHI (aries ... pisces) and LANG (hi or en). Each morning this script
  1. sorts them into one Brevo list per sign and language,
  2. creates one campaign per list that has readers and sends it. Brevo handles unsubscribes and bounces.
A campaign's name carries the date, so running this twice in a day never sends the same email twice.

This repository and its logs are public: print counts only, never an address or a Brevo response body.

    python pipeline/send_horoscope.py             send today's emails (does nothing without BREVO_API_KEY)
    python pipeline/send_horoscope.py --setup     create the attributes and lists in Brevo, send nothing
    python pipeline/send_horoscope.py --preview leo hi out.html     write one email to a file
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import astro  # noqa: E402
import horoscope as H  # noqa: E402
import sitegen  # noqa: E402

API = os.environ.get("BREVO_API_URL", "https://api.brevo.com/v3")
KEY = os.environ.get("BREVO_API_KEY", "").strip()
MAIN = "Rashifal subscribers"
DAILY_LIMIT = 300  # Brevo's free plan
esc = sitegen.esc


class BrevoError(Exception):
    pass


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"api-key": KEY, "accept": "application/json", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        try:
            code = json.loads(e.read()).get("code", "")
        except ValueError:
            code = ""
        raise BrevoError(f"{method} {path.split('?')[0]}: HTTP {e.code} {code}") from None
    except urllib.error.URLError as e:
        raise BrevoError(f"{method} {path.split('?')[0]}: {type(e.reason).__name__}") from None


def pages(path, key, size):
    """Every item of a paged Brevo collection."""
    out, sep = [], "&" if "?" in path else "?"
    while True:
        got = call("GET", f"{path}{sep}limit={size}&offset={len(out)}").get(key) or []
        out += got
        if len(got) < size:
            return out


def list_name(sign, lang):
    return f"Rashifal {sign} {lang}"


def setup():
    """Make sure the attributes and lists exist. Returns {list name: id}."""
    have = {a["name"] for a in call("GET", "/contacts/attributes").get("attributes", [])}
    for a in ("RASHI", "LANG"):
        if a not in have:
            call("POST", f"/contacts/attributes/normal/{a}", {"type": "text"})
            print("Created attribute", a)
    lists = {x["name"]: x["id"] for x in pages("/contacts/lists", "lists", 50)}
    wanted = [MAIN] + [list_name(k, g) for k in astro.KEYS for g in ("hi", "en")]
    missing = [n for n in wanted if n not in lists]
    if missing:
        folders = {f["name"]: f["id"] for f in pages("/contacts/folders", "folders", 50)}
        folder = folders.get("Newswalas") or call("POST", "/contacts/folders", {"name": "Newswalas"})["id"]
        for n in missing:
            lists[n] = call("POST", "/contacts/lists", {"name": n, "folderId": folder})["id"]
        print(f"Created {len(missing)} lists")
    return {n: lists[n] for n in wanted}


def sort_subscribers(lists):
    """Put every active subscriber in the list for their sign and language, and nobody else. Returns {(sign, lang): count}."""
    want, skipped = {(k, g): set() for k in astro.KEYS for g in ("hi", "en")}, 0
    for c in pages(f"/contacts/lists/{lists[MAIN]}/contacts", "contacts", 500):
        if c.get("emailBlacklisted"):
            continue
        a = c.get("attributes") or {}
        sign, lang = str(a.get("RASHI") or "").strip().lower(), str(a.get("LANG") or "hi").strip().lower()
        if sign in H.SIGN:
            want[sign, "en" if lang == "en" else "hi"].add(c["id"])
        else:
            skipped += 1
    if skipped:
        print(f"::warning::{skipped} subscribers have no sign and get no email")
    for (sign, lang), ids in want.items():
        lid = lists[list_name(sign, lang)]
        now = {c["id"] for c in pages(f"/contacts/lists/{lid}/contacts", "contacts", 500)}
        for verb, change in (("add", sorted(ids - now)), ("remove", sorted(now - ids))):
            for i in range(0, len(change), 150):
                call("POST", f"/contacts/lists/{lid}/contacts/{verb}", {"ids": change[i:i + 150]})
    return {k: len(v) for k, v in want.items()}


def email(sign, lang, date, day, cfg):
    """(subject, preview line, HTML) of one email."""
    s, x, i = H.SIGN[sign], day["s"][sign], 0 if lang == "hi" else 1
    base, when = cfg["base_url"], H.date_text(date, lang)
    name = s[2] if lang == "hi" else s[1]
    if lang == "hi":
        subject, head = f"{name} राशिफल, {when}", f"आज का {name} राशिफल"
        sky = f"चंद्रमा: {day['moon'][0]} · नक्षत्र: {day['nak'][0]} · तिथि: {day['tithi'][0]}"
        more, news, stop = "सभी राशियों का राशिफल पढ़ें", "आज की ताज़ा ख़बरें", "यह ईमेल बंद करें"
        why = "आपको यह ईमेल इसलिए मिला क्योंकि आपने Newswalas पर रोज़ का राशिफल मांगा था।"
    else:
        subject, head = f"{name} horoscope, {when}", f"Today's {name} horoscope"
        sky = f"Moon: {day['moon'][1]} · Nakshatra: {day['nak'][1]} · Tithi: {day['tithi'][1]}"
        more, news, stop = "Read all 12 signs", "Today's news", "Stop these emails"
        why = "You are getting this email because you asked Newswalas for a daily horoscope."
    addr = (cfg.get("postal_address") or "").strip()
    font = "font-family:'Noto Sans Devanagari','Noto Sans',Arial,sans-serif"
    chips = "".join(f'<span style="display:inline-block;margin:0 6px 8px 0;padding:5px 12px;border:1px solid #dde2ec;border-radius:16px;font-size:14px">{esc(f)}</span>' for f in H.facts(x, lang))
    page = f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(subject)}</title></head>
<body style="margin:0;padding:0;background:#f3f5fa;color:#0b1530;{font}">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f5fa"><tr><td align="center" style="padding:20px 10px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:10px;overflow:hidden;{font}">
<tr><td style="background:#091b44;border-bottom:3px solid #fd5302;padding:14px 24px"><a href="{base}" style="text-decoration:none;color:#ffffff;font-size:20px;font-weight:bold"><img src="{base}brand/logo-word-dark.png" alt="Newswalas" width="170" style="display:block;border:0;color:#ffffff"></a></td></tr>
<tr><td style="padding:26px 24px 8px"><p style="margin:0 0 4px;font-size:14px;color:#4f5a70">{esc(when)}</p>
<h1 style="margin:0 0 14px;font-size:26px;line-height:1.4">{esc(head)}</h1>
<p style="margin:0 0 18px;font-size:18px;line-height:1.7">{esc(x['t'][i])}</p>
<p style="margin:0 0 6px">{chips}</p>
<p style="margin:0 0 20px;font-size:13px;color:#4f5a70">{esc(sky)}</p>
<p style="margin:0 0 22px"><a href="{base}astrology/" style="display:inline-block;background:#fd5302;color:#091b44;font-weight:bold;font-size:16px;text-decoration:none;padding:12px 22px;border-radius:24px">{more}</a>
&nbsp; <a href="{base}" style="font-size:15px;color:#091b44">{news}</a></p></td></tr>
<tr><td style="border-top:1px solid #dde2ec;padding:16px 24px 22px;font-size:12px;line-height:1.6;color:#4f5a70">{H.NOTE[lang]}<br><br>{why} <a href="{{{{ unsubscribe }}}}" style="color:#091b44">{stop}</a>{'<br>' + esc(addr) if addr else ''}</td></tr>
</table></td></tr></table></body></html>
"""
    return subject, " ".join(x["t"][i].split()[:14]) + "…", page


def send(date, cfg):
    lists = setup()
    counts = sort_subscribers(lists)
    total = sum(counts.values())
    print(f"{total} subscribers across {sum(1 for n in counts.values() if n)} sign and language groups")
    if total > DAILY_LIMIT * 0.8:
        print(f"::warning::{total} subscribers: Brevo's free plan sends {DAILY_LIMIT} emails a day, so it is time for a paid plan")
    if not total:
        return 0
    done = {}
    for off in (0, 50):  # today's campaigns are among the newest
        for c in call("GET", f"/emailCampaigns?limit=50&offset={off}&sort=desc&excludeHtmlContent=true").get("campaigns") or []:
            done[c["name"]] = c
    sender, day, failed = cfg["horoscope_email"], H.for_day(date), 0
    for (sign, lang), n in counts.items():
        if not n:
            continue
        name = f"Rashifal {date.isoformat()} {sign} {lang}"
        old = done.get(name)
        if old and old.get("status") != "draft":
            print(name, "was already sent")
            continue
        try:
            if old:  # an earlier run made it but could not send it
                cid = old["id"]
            else:
                subject, preview, page = email(sign, lang, date, day, cfg)
                cid = call("POST", "/emailCampaigns", {
                    "name": name, "subject": subject, "previewText": preview, "htmlContent": page,
                    "sender": {"name": sender["sender_name"], "email": sender["sender_email"]},
                    "recipients": {"listIds": [lists[list_name(sign, lang)]]}})["id"]
            call("POST", f"/emailCampaigns/{cid}/sendNow")
            print(f"{name}: sent to {n}")
        except BrevoError as e:
            failed += 1
            print(f"::error::{name}: {e}")
    return 1 if failed else 0


def main(argv):
    cfg, date = sitegen.settings(), H.today()
    if argv[:1] == ["--preview"]:
        sign, lang, out = argv[1:]
        open(out, "w", encoding="utf-8").write(email(sign, lang, date, H.for_day(date), cfg)[2])
        return 0
    if not KEY:
        print("BREVO_API_KEY is not set: horoscope emails are off")
        return 0
    try:
        if argv == ["--setup"]:
            setup()
            print("Brevo is ready")
            return 0
        return send(date, cfg)
    except BrevoError as e:
        print(f"::error::{e}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""The day panel on the home page: panchang and weather. build() writes site/today.js, read by todayPanel() in site/index.html.

    python pipeline/today.py 2026-12-24         prints that day's panchang
    python pipeline/today.py years 1950 2050    writes site/panchang/<year>.json, for the date picker in the panel. These files do
                                                not change from day to day: run it again only after changing the sums below.

Panchang: tithi, nakshatra and yoga at sunrise in New Delhi with the time each one ends, from the Sun and Moon positions in
astro.py. Written 45 days ahead, so the panel stays right even if no edition is published for a while. Sunrise, sunset and
Rahu Kaal depend on the reader's city and are worked out in the browser.

Weather: hourly forecasts from MET Norway (api.met.no, CC BY 4.0, free for any use, credited in the panel). Its terms ask callers
to say who they are: set "weather_user_agent" in site.json. Empty means no weather. Only this script calls the service,
never a reader's browser. If a city cannot be fetched, its last forecast is used until it runs out."""
import concurrent.futures
import datetime as dt
import json
import os
import sys
import urllib.request

import astro
from astro import IST

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "today.js")
YEARS = os.path.join(ROOT, "site", "panchang")

# key, English, Hindi, latitude, longitude, state (the state's first city is shown to readers who chose that state)
CITIES = [
    ("delhi", "New Delhi", "नई दिल्ली", 28.61, 77.21, "delhi"),
    ("lucknow", "Lucknow", "लखनऊ", 26.85, 80.95, "uttar-pradesh"), ("kanpur", "Kanpur", "कानपुर", 26.45, 80.33, "uttar-pradesh"),
    ("varanasi", "Varanasi", "वाराणसी", 25.32, 82.97, "uttar-pradesh"), ("prayagraj", "Prayagraj", "प्रयागराज", 25.44, 81.85, "uttar-pradesh"),
    ("agra", "Agra", "आगरा", 27.18, 78.01, "uttar-pradesh"), ("meerut", "Meerut", "मेरठ", 28.98, 77.71, "uttar-pradesh"),
    ("gorakhpur", "Gorakhpur", "गोरखपुर", 26.76, 83.37, "uttar-pradesh"), ("bareilly", "Bareilly", "बरेली", 28.37, 79.43, "uttar-pradesh"),
    ("noida", "Noida", "नोएडा", 28.54, 77.39, "uttar-pradesh"), ("ayodhya", "Ayodhya", "अयोध्या", 26.80, 82.20, "uttar-pradesh"),
    ("agartala", "Agartala", "अगरतला", 23.83, 91.28, "tripura"), ("ahmedabad", "Ahmedabad", "अहमदाबाद", 23.02, 72.57, "gujarat"),
    ("aizawl", "Aizawl", "आइज़ोल", 23.73, 92.72, "mizoram"), ("amaravati", "Amaravati", "अमरावती", 16.51, 80.52, "andhra-pradesh"),
    ("bengaluru", "Bengaluru", "बेंगलुरु", 12.97, 77.59, "karnataka"), ("bhopal", "Bhopal", "भोपाल", 23.26, 77.41, "madhya-pradesh"),
    ("bhubaneswar", "Bhubaneswar", "भुवनेश्वर", 20.30, 85.82, "odisha"), ("chandigarh", "Chandigarh", "चंडीगढ़", 30.73, 76.78, "chandigarh"),
    ("chennai", "Chennai", "चेन्नई", 13.08, 80.27, "tamil-nadu"), ("daman", "Daman", "दमन", 20.40, 72.83, "dnh-daman-diu"),
    ("dehradun", "Dehradun", "देहरादून", 30.32, 78.03, "uttarakhand"), ("gangtok", "Gangtok", "गंगटोक", 27.33, 88.61, "sikkim"),
    ("gurugram", "Gurugram", "गुरुग्राम", 28.46, 77.03, "haryana"), ("guwahati", "Guwahati", "गुवाहाटी", 26.14, 91.74, "assam"),
    ("hyderabad", "Hyderabad", "हैदराबाद", 17.39, 78.49, "telangana"), ("imphal", "Imphal", "इंफाल", 24.82, 93.94, "manipur"),
    ("indore", "Indore", "इंदौर", 22.72, 75.86, "madhya-pradesh"), ("itanagar", "Itanagar", "ईटानगर", 27.08, 93.61, "arunachal-pradesh"),
    ("jaipur", "Jaipur", "जयपुर", 26.91, 75.79, "rajasthan"), ("kavaratti", "Kavaratti", "कवरत्ती", 10.57, 72.64, "lakshadweep"),
    ("kohima", "Kohima", "कोहिमा", 25.67, 94.11, "nagaland"), ("kolkata", "Kolkata", "कोलकाता", 22.57, 88.36, "west-bengal"),
    ("leh", "Leh", "लेह", 34.16, 77.58, "ladakh"), ("ludhiana", "Ludhiana", "लुधियाना", 30.90, 75.86, "punjab"),
    ("mumbai", "Mumbai", "मुंबई", 19.08, 72.88, "maharashtra"), ("nagpur", "Nagpur", "नागपुर", 21.15, 79.09, "maharashtra"),
    ("panaji", "Panaji", "पणजी", 15.49, 73.83, "goa"), ("patna", "Patna", "पटना", 25.59, 85.14, "bihar"),
    ("port-blair", "Sri Vijaya Puram", "श्री विजयपुरम", 11.62, 92.73, "andaman-nicobar"), ("puducherry", "Puducherry", "पुडुचेरी", 11.94, 79.81, "puducherry"),
    ("pune", "Pune", "पुणे", 18.52, 73.86, "maharashtra"), ("raipur", "Raipur", "रायपुर", 21.25, 81.63, "chhattisgarh"),
    ("ranchi", "Ranchi", "रांची", 23.34, 85.31, "jharkhand"), ("shillong", "Shillong", "शिलांग", 25.58, 91.89, "meghalaya"),
    ("shimla", "Shimla", "शिमला", 31.10, 77.17, "himachal-pradesh"), ("srinagar", "Srinagar", "श्रीनगर", 34.08, 74.80, "jammu-kashmir"),
    ("thiruvananthapuram", "Thiruvananthapuram", "तिरुवनंतपुरम", 8.52, 76.94, "kerala"),
]

# ---------------------------------------------------------------- panchang
MONTHS = [("Chaitra", "चैत्र"), ("Vaishakha", "वैशाख"), ("Jyeshtha", "ज्येष्ठ"), ("Ashadha", "आषाढ़"), ("Shravana", "श्रावण"), ("Bhadrapada", "भाद्रपद"),
          ("Ashwin", "आश्विन"), ("Kartik", "कार्तिक"), ("Margashirsha", "मार्गशीर्ष"), ("Pausha", "पौष"), ("Magha", "माघ"), ("Phalguna", "फाल्गुन")]
YOGAS = [("Vishkambha", "विष्कंभ"), ("Priti", "प्रीति"), ("Ayushman", "आयुष्मान"), ("Saubhagya", "सौभाग्य"), ("Shobhana", "शोभन"), ("Atiganda", "अतिगंड"),
         ("Sukarma", "सुकर्मा"), ("Dhriti", "धृति"), ("Shula", "शूल"), ("Ganda", "गंड"), ("Vriddhi", "वृद्धि"), ("Dhruva", "ध्रुव"), ("Vyaghata", "व्याघात"),
         ("Harshana", "हर्षण"), ("Vajra", "वज्र"), ("Siddhi", "सिद्धि"), ("Vyatipata", "व्यतीपात"), ("Variyana", "वरीयान"), ("Parigha", "परिघ"), ("Shiva", "शिव"),
         ("Siddha", "सिद्ध"), ("Sadhya", "साध्य"), ("Shubha", "शुभ"), ("Shukla", "शुक्ल"), ("Brahma", "ब्रह्म"), ("Indra", "इंद्र"), ("Vaidhriti", "वैधृति")]


def _tithi(t):
    sun, moon = astro.longitudes(t)
    return ((moon - sun) % 360) / 12


def _nakshatra(t):
    return astro.longitudes(t)[1] / (360 / 27)


def _yoga(t):
    return sum(astro.longitudes(t)) % 360 / (360 / 27)


def tithi_name(n):
    if n in (14, 29):
        return ("पूर्णिमा", "Purnima") if n == 14 else ("अमावस्या", "Amavasya")
    en, hi = astro.TITHIS[n % 15]
    return ("शुक्ल " if n < 15 else "कृष्ण ") + hi, ("Shukla " if n < 15 else "Krishna ") + en


def _end(f, t):
    """The minute at which the part (tithi, nakshatra or yoga) running at t gives way to the next."""
    now, lo = int(f(t)), t
    hi = lo + dt.timedelta(hours=1)
    while int(f(hi)) == now:
        lo, hi = hi, hi + dt.timedelta(hours=1)
    while hi - lo > dt.timedelta(seconds=5):
        mid = lo + (hi - lo) / 2
        lo, hi = (mid, hi) if int(f(mid)) == now else (lo, mid)
    return hi


def _new_moon(t, step):
    """The nearest new moon before (step -1) or after (step 1) t."""
    a = t
    while True:
        b = a + dt.timedelta(hours=6 * step)
        early, late = (a, b) if step > 0 else (b, a)
        if _tithi(late) < _tithi(early):
            while late - early > dt.timedelta(minutes=1):
                mid = early + (late - early) / 2
                early, late = (mid, late) if _tithi(mid) > 15 else (early, mid)
            return late
        a = b


def month(rise):
    """The lunar month as reckoned in north India (it ends at the full moon) as a place in MONTHS, plus 12 for an extra (adhik)
    month, and the Vikram Samvat year."""
    a, b = (int(astro.longitudes(_new_moon(rise, s))[0] // 30) for s in (-1, 1))
    m, extra = (a + 1) % 12, a == b  # the Sun enters no new sign: an extra (adhik) month
    year = rise.year + (56 if rise.month <= 4 and m >= 6 else 57)  # the year turns at the new moon that starts Chaitra
    if _tithi(rise) >= 15 and not extra:
        m = (m + 1) % 12
    return m + 12 * extra, year


PARTS = {"t": (_tithi, [tithi_name(n) for n in range(30)]), "n": (_nakshatra, [x[::-1] for x in astro.NAKSHATRAS]), "y": (_yoga, [x[::-1] for x in YOGAS])}


def numbers(date):
    """[tithi, end, nakshatra, end, yoga, end, month, Vikram Samvat]: places in PARTS and MONTHS, ends in minutes after midnight IST."""
    rise, midnight, out = astro.sunrise(date), dt.datetime(date.year, date.month, date.day, tzinfo=IST), []
    for f, _ in PARTS.values():
        out += [int(f(rise)), round((_end(f, rise) - midnight).total_seconds() / 60)]
    return [*out, *month(rise)]


def panchang(date):
    """{"t"/"n"/"y": [Hindi, English, end (minutes since 1970), next in Hindi, next in English], "m": [Hindi, English month], "vs": year}
    The same as dayFrom() in site/index.html makes from a year file."""
    x = numbers(date)
    base = round(dt.datetime(date.year, date.month, date.day, tzinfo=IST).timestamp() / 60)
    out = {k: [*names[x[2 * i]], base + x[2 * i + 1], *names[(x[2 * i] + 1) % len(names)]] for i, (k, (_, names)) in enumerate(PARTS.items())}
    en, hi = MONTHS[x[6] % 12]
    return {**out, "m": ["अधिक " + hi, "Adhik " + en] if x[6] > 11 else [hi, en], "vs": x[7]}


def write_year(year):
    """site/panchang/<year>.json: numbers() for each day from 1 January."""
    first = dt.date(year, 1, 1)
    days = [numbers(first + dt.timedelta(days=n)) for n in range((dt.date(year + 1, 1, 1) - first).days)]
    os.makedirs(YEARS, exist_ok=True)
    json.dump(days, open(os.path.join(YEARS, f"{year}.json"), "w", encoding="utf-8"), separators=(",", ":"))


# ---------------------------------------------------------------- weather
def sky(code):
    """One letter for a MET Norway symbol code such as "lightrainshowers_day"."""
    code = code.split("_")[0]
    for part, letter in (("thunder", "t"), ("snow", "s"), ("sleet", "s"), ("heavyrain", "h"), ("lightrain", "l"), ("rain", "r"), ("fog", "g"),
                         ("partlycloudy", "p"), ("cloudy", "k"), ("fair", "f"), ("clearsky", "c")):
        if part in code:
            return letter
    return "k"


def forecast(city, agent):
    """{hour (since 1970): (temperature, sky letter)} for about two days."""
    url = f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={city[3]}&lon={city[4]}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": agent}), timeout=20) as r:
        series = json.load(r)["properties"]["timeseries"]
    out = {}
    for x in series:
        d = x["data"]
        if "next_1_hours" in d:
            h = int(dt.datetime.fromisoformat(x["time"].replace("Z", "+00:00")).timestamp() // 3600)
            out[h] = (round(d["instant"]["details"]["air_temperature"]), sky(d["next_1_hours"]["summary"]["symbol_code"]))
    return dict(list(out.items())[:54])


def last_weather():
    """The forecasts in the today.js of the last edition, as {city: {hour: (temperature, sky letter)}}."""
    try:
        text = open(OUT, encoding="utf-8").read()
        saved = json.loads(text[text.index("{"):text.rindex(";")])["weather"]
        return {c: {w["from"] + i: (t, w["sky"][i]) for i, t in enumerate(w["temp"]) if t is not None} for c, w in saved.items()}
    except (OSError, ValueError, KeyError):
        return {}


def weather(agent, now):
    """{city: {"from": first hour, "temp": [...], "sky": letters}}, one entry an hour. Keeps the hours since yesterday, so that the
    day's high and low stay known in the evening."""
    if not agent:
        return {}
    old = last_weather()
    first, new, failed = int(now.timestamp() // 3600) - 24, {}, []

    def one(c):
        try:
            return c[0], forecast(c, agent)
        except Exception as e:
            failed.append(f"{c[0]}: {type(e).__name__}: {e}")
            return c[0], {}

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for key, hours in pool.map(one, CITIES):
            both = {h: v for h, v in {**old.get(key, {}), **hours}.items() if h >= first}
            if both:
                span = range(min(both), max(both) + 1)
                new[key] = {"from": span[0], "temp": [both[h][0] if h in both else None for h in span],
                            "sky": "".join(both[h][1] if h in both else "-" for h in span)}
    if failed:
        print(f"::warning::weather not updated for {len(failed)} of {len(CITIES)} cities, for example {failed[0]}")
    return new


def build(cfg):
    now = dt.datetime.now(IST)
    days = {}
    for n in range(-1, 45):
        d = now.date() + dt.timedelta(days=n)
        days[d.isoformat()] = panchang(d)
    names = {**{k: v[1] for k, v in PARTS.items()}, "m": [x[::-1] for x in MONTHS]}
    out = {"cities": CITIES, "names": names, "days": days, "weather": weather(str(cfg.get("weather_user_agent") or "").strip(), now)}
    open(OUT, "w", encoding="utf-8").write("/* Generated by pipeline/today.py. Weather: MET Norway, CC BY 4.0 */\n"
                                           f"window.TODAY={json.dumps(out, ensure_ascii=False, separators=(',', ':'))};\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["years"]:
        with concurrent.futures.ProcessPoolExecutor() as pool:
            list(pool.map(write_year, range(int(sys.argv[2]), int(sys.argv[3]) + 1)))
        sys.exit()
    for a in sys.argv[1:] or [dt.datetime.now(IST).date().isoformat()]:
        p = panchang(dt.date.fromisoformat(a))
        print(a, p["m"][1], p["vs"], *(f"| {p[k][1]} until {dt.datetime.fromtimestamp(p[k][2] * 60, IST):%d %b %H:%M}" for k in "tny"))

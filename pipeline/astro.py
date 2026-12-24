"""Moon position and panchang for the daily rashifal (Vedic: sidereal zodiac, Lahiri ayanamsha), as at sunrise in New Delhi.

    python pipeline/astro.py 2026-12-24     prints that day's facts, including each sign's Moon house (used by HOROSCOPE.md)
"""
import datetime as dt
import math
import sys

import ephem

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

# key, English, Hindi, Hindi name in Latin letters, symbol, name letters (Hindi), name letters (English).
# Keep key, names and symbol in step with SIGNS in site/index.html.
SIGNS = [
    ("aries", "Aries", "मेष", "Mesh", "♈", "चू, चे, चो, ला, ली, लू, ले, लो, अ", "Chu, Che, Cho, La, Li, Lu, Le, Lo, A"),
    ("taurus", "Taurus", "वृषभ", "Vrishabh", "♉", "ई, उ, ए, ओ, वा, वी, वू, वे, वो", "I, U, E, O, Va, Vi, Vu, Ve, Vo"),
    ("gemini", "Gemini", "मिथुन", "Mithun", "♊", "का, की, कू, घ, ङ, छ, के, को, हा", "Ka, Ki, Ku, Gha, Chha, Ke, Ko, Ha"),
    ("cancer", "Cancer", "कर्क", "Kark", "♋", "ही, हू, हे, हो, डा, डी, डू, डे, डो", "Hi, Hu, He, Ho, Da, Di, Du, De, Do"),
    ("leo", "Leo", "सिंह", "Singh", "♌", "मा, मी, मू, मे, मो, टा, टी, टू, टे", "Ma, Mi, Mu, Me, Mo, Ta, Ti, Tu, Te"),
    ("virgo", "Virgo", "कन्या", "Kanya", "♍", "टो, पा, पी, पू, ष, ण, ठ, पे, पो", "To, Pa, Pi, Pu, Sha, Na, Tha, Pe, Po"),
    ("libra", "Libra", "तुला", "Tula", "♎", "रा, री, रू, रे, रो, ता, ती, तू, ते", "Ra, Ri, Ru, Re, Ro, Ta, Ti, Tu, Te"),
    ("scorpio", "Scorpio", "वृश्चिक", "Vrishchik", "♏", "तो, ना, नी, नू, ने, नो, या, यी, यू", "To, Na, Ni, Nu, Ne, No, Ya, Yi, Yu"),
    ("sagittarius", "Sagittarius", "धनु", "Dhanu", "♐", "ये, यो, भा, भी, भू, धा, फा, ढा, भे", "Ye, Yo, Bha, Bhi, Bhu, Dha, Pha, Dha, Bhe"),
    ("capricorn", "Capricorn", "मकर", "Makar", "♑", "भो, जा, जी, खी, खू, खे, खो, गा, गी", "Bho, Ja, Ji, Khi, Khu, Khe, Kho, Ga, Gi"),
    ("aquarius", "Aquarius", "कुंभ", "Kumbh", "♒", "गू, गे, गो, सा, सी, सू, से, सो, दा", "Gu, Ge, Go, Sa, Si, Su, Se, So, Da"),
    ("pisces", "Pisces", "मीन", "Meen", "♓", "दी, दू, थ, झ, ञ, दे, दो, चा, ची", "Di, Du, Tha, Jha, De, Do, Cha, Chi"),
]
KEYS = [s[0] for s in SIGNS]

NAKSHATRAS = [("Ashwini", "अश्विनी"), ("Bharani", "भरणी"), ("Krittika", "कृत्तिका"), ("Rohini", "रोहिणी"), ("Mrigashira", "मृगशिरा"),
              ("Ardra", "आर्द्रा"), ("Punarvasu", "पुनर्वसु"), ("Pushya", "पुष्य"), ("Ashlesha", "आश्लेषा"), ("Magha", "मघा"),
              ("Purva Phalguni", "पूर्वा फाल्गुनी"), ("Uttara Phalguni", "उत्तरा फाल्गुनी"), ("Hasta", "हस्त"), ("Chitra", "चित्रा"),
              ("Swati", "स्वाति"), ("Vishakha", "विशाखा"), ("Anuradha", "अनुराधा"), ("Jyeshtha", "ज्येष्ठा"), ("Mula", "मूल"),
              ("Purva Ashadha", "पूर्वाषाढ़ा"), ("Uttara Ashadha", "उत्तराषाढ़ा"), ("Shravana", "श्रवण"), ("Dhanishta", "धनिष्ठा"),
              ("Shatabhisha", "शतभिषा"), ("Purva Bhadrapada", "पूर्वा भाद्रपद"), ("Uttara Bhadrapada", "उत्तरा भाद्रपद"), ("Revati", "रेवती")]
TITHIS = [("Pratipada", "प्रतिपदा"), ("Dwitiya", "द्वितीया"), ("Tritiya", "तृतीया"), ("Chaturthi", "चतुर्थी"), ("Panchami", "पंचमी"),
          ("Shashthi", "षष्ठी"), ("Saptami", "सप्तमी"), ("Ashtami", "अष्टमी"), ("Navami", "नवमी"), ("Dashami", "दशमी"),
          ("Ekadashi", "एकादशी"), ("Dwadashi", "द्वादशी"), ("Trayodashi", "त्रयोदशी"), ("Chaturdashi", "चतुर्दशी")]


def _utc(t):
    return ephem.Date(t.astimezone(dt.timezone.utc).replace(tzinfo=None))


def sunrise(date):
    """Sunrise in New Delhi (upper edge of the Sun, with refraction), as an IST datetime."""
    o = ephem.Observer()
    o.lat, o.lon, o.pressure, o.horizon = "28.6139", "77.2090", 0, "-0:34"  # ephem adds the Sun's radius itself
    o.date = _utc(dt.datetime(date.year, date.month, date.day, tzinfo=IST))
    return o.next_rising(ephem.Sun()).datetime().replace(tzinfo=dt.timezone.utc).astimezone(IST)


PLANETS = {"sun": ephem.Sun, "mars": ephem.Mars, "mercury": ephem.Mercury, "jupiter": ephem.Jupiter, "venus": ephem.Venus, "saturn": ephem.Saturn}


def longitudes(when, bodies=(ephem.Sun, ephem.Moon)):
    """Sidereal longitudes (degrees) at an aware datetime, by default of the Sun and Moon."""
    d = _utc(when)
    # Lahiri ayanamsha: 23.853 degrees at J2000, growing by precession (50.29 arcseconds a year)
    ayan = 23.853 + (d - ephem.J2000) / 365.25 * 50.29 / 3600
    out = []
    for body in [b(d) for b in bodies]:
        lon = math.degrees(ephem.Ecliptic(ephem.Equatorial(body.g_ra, body.g_dec, epoch=d), epoch=d).lon)
        out.append((lon - ayan) % 360)
    return out


def moon_leaves(when):
    """The date (IST) on which the Moon leaves the sign it is in."""
    sign, t = int(longitudes(when)[1] // 30), when
    while int(longitudes(t)[1] // 30) == sign:
        t += dt.timedelta(minutes=20)
    return t.astimezone(IST).date()


def day(date):
    """Facts for one day: Moon sign, nakshatra and tithi at sunrise, the Moon's house counted from each sign, the date the
    Moon leaves its sign, and the sign (0 = Aries) each planet is in."""
    rise = sunrise(date)
    sun, moon = longitudes(rise)
    m, t = int(moon // 30), int(((moon - sun) % 360) // 12)
    if t == 14:
        tithi = ("Purnima", "पूर्णिमा")
    elif t == 29:
        tithi = ("Amavasya", "अमावस्या")
    else:
        en, hi = TITHIS[t % 15]
        tithi = (("Shukla " if t < 15 else "Krishna ") + en, ("शुक्ल " if t < 15 else "कृष्ण ") + hi)
    return {"date": date.isoformat(), "sunrise": rise.strftime("%H:%M"), "moon": KEYS[m], "leaves": moon_leaves(rise), "planets": {k: int(x // 30) for k, x in zip(PLANETS, longitudes(rise, PLANETS.values()))},
            "nakshatra": NAKSHATRAS[int(moon / (360 / 27))],
            "tithi": tithi, "house": {k: (m - i) % 12 + 1 for i, k in enumerate(KEYS)}}


if __name__ == "__main__":
    for a in sys.argv[1:] or [dt.datetime.now(IST).date().isoformat()]:
        f = day(dt.date.fromisoformat(a))
        print(f["date"], "sunrise", f["sunrise"], "| Moon in", f["moon"], "|", f["nakshatra"][0], "|", f["tithi"][0])
        print("  Planets:", ", ".join(f"{k} in {KEYS[i]}" for k, i in f["planets"].items()))
        print("  Moon's house from each sign:", ", ".join(f"{k} {h}" for k, h in f["house"].items()))

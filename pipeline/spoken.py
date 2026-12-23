"""Turns a story's text into the words a newsreader would say, before it goes to the voice in pipeline/voice.py.

"10:30 बजे" becomes "साढ़े दस बजे", "₹1,250 करोड़" "एक हज़ार दो सौ पचास करोड़ रुपये", "FIR" "एफ आई आर" and "डॉ." "डॉक्टर".
When the site says a word wrongly, add it to SAY_HI or SAY_EN: the story's audio is then recorded again on the next run
only for stories whose spoken text changed. Try a line with:  python pipeline/spoken.py hi "टी20 में 10:30 बजे"
"""
import re
import sys
import unicodedata

# Whole words, written the way they sound. Latin words in Hindi stories, and short forms that are said as words, not letters.
SAY_HI = {
    "NEET": "नीट", "SEBI": "सेबी", "BRICS": "ब्रिक्स", "AAP": "आप", "NASA": "नासा", "ISRO": "इसरो", "NATO": "नाटो",
    "AIIMS": "एम्स", "OPEC": "ओपेक", "SAARC": "सार्क", "QUAD": "क्वाड", "UNICEF": "यूनिसेफ़", "UNESCO": "यूनेस्को", "COVID": "कोविड",
    "NABARD": "नाबार्ड", "RERA": "रेरा", "POCSO": "पॉक्सो", "FIFA": "फ़ीफ़ा", "SAFF": "सैफ़", "GATE": "गेट", "CAT": "कैट",
    "CLAT": "क्लैट", "PAN": "पैन", "SIM": "सिम", "VIP": "वीआईपी", "ASEAN": "आसियान", "IMAX": "आइमैक्स", "BIMSTEC": "बिम्सटेक",
    "OpenAI": "ओपन ए आई", "ChatGPT": "चैट जी पी टी", "Nvidia": "एनविडिया", "Google": "गूगल", "Apple": "ऐपल", "Microsoft": "माइक्रोसॉफ़्ट",
    "Meta": "मेटा", "WhatsApp": "व्हाट्सऐप", "YouTube": "यूट्यूब", "Instagram": "इंस्टाग्राम", "Facebook": "फ़ेसबुक", "Amazon": "अमेज़न",
    "Tesla": "टेस्ला", "iPhone": "आईफ़ोन", "Netflix": "नेटफ़्लिक्स", "Newswalas": "न्यूज़वालाज़", "Claude": "क्लॉड", "Gemini": "जेमिनाई",
    "Lok": "लोक", "Sabha": "सभा", "S&P": "एस एंड पी", "R&D": "आर एंड डी", "vs": "बनाम",
    "डॉ.": "डॉक्टर", "प्रो.": "प्रोफ़ेसर", "रु.": "रुपये", "पं.": "पंडित", "मो.": "मोहम्मद", "कि.मी.": "किलोमीटर",
    "किमी": "किलोमीटर", "मिमी": "मिलीमीटर", "सेमी": "सेंटीमीटर", "किग्रा": "किलोग्राम",
}
SAY_EN = {
    "NEET": "neet", "SEBI": "sebi", "BRICS": "bricks", "AAP": "aap", "NASA": "nasa", "ISRO": "isro", "NATO": "nato", "AIIMS": "aims",
    "OPEC": "opec", "SAARC": "sark", "QUAD": "quad", "UNICEF": "unicef", "UNESCO": "unesco", "COVID": "covid", "NABARD": "nabard",
    "RERA": "rera", "POCSO": "pocso", "FIFA": "fifa", "GATE": "gate", "CAT": "cat", "CLAT": "clat", "PAN": "pan", "SIM": "sim",
    "ASEAN": "asean", "IMAX": "imax", "BIMSTEC": "bimstec", "OpenAI": "Open A I", "ChatGPT": "Chat G P T", "S&P": "S and P", "R&D": "R and D",
    "Dr": "Doctor", "Dr.": "Doctor", "Mr.": "Mister", "Mrs.": "Missus", "Ms.": "Miz", "Prof.": "Professor", "St.": "Saint", "No.": "number",
    "Rs.": "Rs", "vs": "versus", "vs.": "versus", "v.": "versus", "km": "kilometres", "kmph": "kilometres per hour", "kg": "kilograms", "mm": "millimetres", "cm": "centimetres",
    "Newswalas": "News-waalaas",
}
LETTERS_HI = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "ए बी सी डी ई एफ जी एच आई जे के एल एम एन ओ पी क्यू आर एस टी यू वी डब्ल्यू एक्स वाई ज़ेड".split()))

HI = """शून्य एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस
छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस
पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ
छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी अस्सी इक्यासी बयासी तिरासी चौरासी
पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे""".split()
EN1 = """zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen
nineteen""".split()
EN10 = "x x twenty thirty forty fifty sixty seventy eighty ninety".split()
UNITS = ((10**7, "करोड़", "crore"), (10**5, "लाख", "lakh"), (1000, "हज़ार", "thousand"), (100, "सौ", "hundred"))


def cardinal(n, lang):
    if n < 100:
        return HI[n] if lang == "hi" else EN1[n] if n < 20 else EN10[n // 10] + ("-" + EN1[n % 10] if n % 10 else "")
    for size, hi, en in UNITS:
        if n >= size:
            rest = n % size
            join = " and " if lang == "en" and size == 100 else " "
            return cardinal(n // size, lang) + " " + (hi if lang == "hi" else en) + (join + cardinal(rest, lang) if rest else "")


def number(s, lang):
    """One written number: 1,25,000 or 5.80 or 2026."""
    whole, _, frac = s.replace(",", "").partition(".")
    n = int(whole or 0)
    if frac:
        return cardinal(n, lang) + (" दशमलव " if lang == "hi" else " point ") + " ".join(cardinal(int(c), lang) for c in frac)
    if len(whole) > 1 and whole[0] == "0" or len(whole) > 9:  # phone numbers, codes
        return " ".join(cardinal(int(c), lang) for c in whole)
    if len(whole) == 4 and "," not in s:  # years: 1947, 2026
        a, b = divmod(n, 100)
        if lang == "hi" and 11 <= a <= 19:
            return HI[a] + " सौ" + (" " + HI[b] if b else "")
        if lang == "en" and (11 <= a <= 19 or a == 20 and b >= 10):
            return cardinal(a, lang) + " " + ("hundred" if not b else "oh " + EN1[b] if b < 10 else cardinal(b, lang))
    return cardinal(n, lang)


NUM = r"\d[\d,]*(?:\.\d+)?|\.\d+"
ORD_HI = {1: "पहल", 2: "दूसर", 3: "तीसर", 4: "चौथ", 6: "छठ"}
ORD_EN = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}


def ordinal(n, end):
    if end in ("वां", "वीं", "वें", "वाँ"):
        return ORD_HI[n] + {"वीं": "ी", "वें": "े"}.get(end, "ा") if n in ORD_HI else cardinal(n, "hi") + end
    head, sep, last = re.match(r"(.*?)([ -]?)(\w+)$", cardinal(n, "en")).groups()
    return head + sep + (ORD_EN.get(last) or (last[:-1] + "ieth" if last.endswith("y") else last + "th"))


def clock(m, lang):
    h, mi, tail = int(m[1]), int(m[2]), m[3] or ""
    if h > 24 or mi > 59:
        return f"{number(m[1], lang)} {number(m[2], lang)}{tail}"
    if lang == "en":
        return number(m[1], lang) + (" hundred hours" if not mi and h > 12 else "" if not mi else " oh " + EN1[mi] if mi < 10 else " " + cardinal(mi, lang)) + tail
    if not tail:  # not a time of day: a run time or a match clock
        return f"{HI[h]} {HI[mi]}"
    h = h - 12 if h > 12 else h
    if mi == 30:
        return {1: "डेढ़", 2: "ढाई"}.get(h, "साढ़े " + HI[h]) + " बजे"
    if mi == 15:
        return ("सवा" if h == 1 else "सवा " + HI[h]) + " बजे"
    if mi == 45:
        return ("पौन" if h == 12 else "पौने " + HI[h + 1]) + " बजे"
    return HI[h] + (" बजे" if not mi else f" बजकर {HI[mi]} मिनट पर")


def acronym(w, lang):
    return " ".join(LETTERS_HI[c] for c in w) if lang == "hi" else " ".join(w)


SCALE = r"(?:\s*(?:करोड़|लाख|हज़ार|अरब|खरब|मिलियन|बिलियन|crore|lakh|million|billion|trillion|thousand))*"
MONEY = {"₹": ("रुपये", "rupees"), "Rs": ("रुपये", "rupees"), "$": ("डॉलर", "dollars"), "€": ("यूरो", "euros"), "£": ("पाउंड", "pounds")}


def spoken(text, lang):
    """text as it should be said, in Hindi ("hi") or English ("en")."""
    hi = lang == "hi"
    pick = lambda a, b: a if hi else b
    t = unicodedata.normalize("NFC", text)
    t = re.sub(r"[\u200b-\u200d\ufeff*_#]", "", t).replace("\u00a0", " ")
    t = re.sub(r"[“”\"‘]|(?<!\w)'|'(?!\w)|’(?!\w)", "", t).replace("’", "'")
    t = re.sub(r"\s*[()\[\]]\s*", ", ", t)
    t = re.sub(r"\s*[—–]\s+|\s+[—–-]\s*", ", ", t).replace("–", "-").replace("—", "-").replace("…", "। " if hi else ". ")
    say = SAY_HI if hi else SAY_EN
    t = re.sub(r"(?<![\w.&])(?:" + "|".join(re.escape(k) for k in sorted(say, key=len, reverse=True)) + r")(?![\w&])", lambda m: say[m[0]], t)
    t = re.sub(r"\b(?:T|टी)-?20(?:I|आई)?(?!\d)", pick("टी ट्वेंटी", "T twenty"), t)
    t = re.sub(r"\b(G|जी)-?(20|7)(?!\d)", lambda m: pick("जी ", "G ") + pick({"20": "ट्वेंटी", "7": "सेवन"}, {"20": "twenty", "7": "seven"})[m[2]], t)
    t = re.sub(r"(₹|Rs\b|[$€£])\s*((?:" + NUM + r"))(" + SCALE + r")", lambda m: f"{m[2]}{m[3]} {MONEY[m[1]][0 if hi else 1]}", t)
    t = re.sub(r"(रुपये|डॉलर|rupees|dollars) (?:रुपये|डॉलर|rupees|dollars)", r"\1", t)
    t = re.sub(r"\s*°\s*C\b", pick(" डिग्री सेल्सियस", " degrees Celsius"), t).replace("°", pick(" डिग्री", " degrees"))
    t = re.sub(r"(\d)\s*%", pick(r"\1 प्रतिशत", r"\1 per cent"), t).replace("&", pick(" और ", " and ")).replace("+", pick(" प्लस ", " plus "))
    t = re.sub(r"(?<![\d:.])(\d{1,2}):(\d{2})(?![\d:.])(\s*बजे)?", lambda m: clock(m, lang), t)
    t = re.sub(r"(\d+)(वां|वाँ|वीं|वें|st\b|nd\b|rd\b|th\b)", lambda m: ordinal(int(m[1]), m[2]), t)
    t = re.sub(r"\b(\d{4})-(\d{2})\b(?!-)", lambda m: number(m[1], lang) + " " + cardinal(int(m[2]), lang), t)  # 2026-27

    def pair(m):  # 10-12 days is "10 to 12"; a score of 3-1 is "3 1"
        a, b = (float(x.replace(",", "") or 0) for x in m.groups())
        return m[1] + (pick(" से ", " to ") if a < b else " ") + m[2]
    t = re.sub(r"(?<![\w-])(\d[\d,]*(?:\.\d+)?)-(\d[\d,]*(?:\.\d+)?)(?![\w-])", pair, t)
    t = re.sub(r"(?<=[^\W\d])-(?=\d)|(?<=\d)-(?=\w)", " ", t)          # NH-24, 50-over
    t = re.sub(r"(?<=\d)(?=[^\W\d])|(?<=[^\W\d])(?=\d)", " ", t)         # एनएच24
    t = re.sub(NUM, lambda m: number(m[0].rstrip(","), lang) + ("," if m[0].endswith(",") else ""), t)
    t = re.sub(r"\b([A-Z]{2,6})(s?)\b", lambda m: (say.get(m[1]) or acronym(m[1], lang)) + pick("", m[2] and "'s"), t)
    t = re.sub(r"\b(?:[A-Z]\.){2,}", lambda m: acronym(m[0].replace(".", ""), lang), t)
    if hi:
        t = re.sub(r"(?<![A-Za-z])[A-Z](?![A-Za-z])", lambda m: LETTERS_HI[m[0]], t)
        t = unicodedata.normalize("NFD", t)
        # The voice trips over these four dotted letters ("मुताबिक़" came out as "मुताबिकर") and says them well without the dot.
        t = re.sub(r"([कखगफ])\u093c", r"\1", t)
    t = re.sub(r"/", " ", t)
    t = re.sub(r"\s+([,।.!?;:])", r"\1", re.sub(r"\s+", " ", t))
    return re.sub(r",(?:\s*,)+", ",", re.sub(r",\s*([।.!?])", r"\1", t)).strip(" ,")


if __name__ == "__main__":
    print(spoken(" ".join(sys.argv[2:]), sys.argv[1]))

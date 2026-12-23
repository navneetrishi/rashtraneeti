"""Find news outlets named in story text.

Stories must read as Newswalas' own writing: the outlets we read are kept in "sources" for checking, but the
headline, dek and body never say "Amar Ujala reported" or "according to ANI" (Navneet, 22 Dec 2026).

Check drafts before pushing them (lists each sentence to rewrite, exits 1 if there are any):
    python3 pipeline/outlets.py inbox/refresh-*.json inbox/briefs.json
Check everything already published:
    python3 pipeline/outlets.py data/stories.json data/briefs.json data/archive/*.json data/timeline/*.json
"""
import json
import re
import sys

EN = """Amar Ujala|Dainik Bhaskar|Dainik Jagran|Daily Jagran|Jagran|Hindustan Times|Live Hindustan|Times of India|
Economic Times|Indian Express|Financial Express|Navbharat Times|Navbharat Live|Prabhat Khabar|Punjab Kesari|Rajasthan Patrika|
Nai Dunia|Naidunia|Haribhoomi|Lokmat Times|Free Press Journal|Deccan Herald|Deccan Chronicle|Telangana Today|
Business Standard|Business Today|BusinessLine|Business Upturn|Moneycontrol|NDTV|India TV|India Today|Aaj Tak|ABP News|
ABP Live|Zee News|Zee Business|News18|News24|TV9|ETV Bharat|Republic TV|Times Now|IBC24|Lalluram|Oneindia|LatestLY|
NewsBytes|Nation ?Press|Asianet News(?:able)?|The Tribune|The Statesman|The Pioneer|Daily Pioneer|The Week|The Hindu|
The Hans India|The Hitavada|The Federal(?! (?:Open|Reserve))|The Print|ThePrint|The Wire|The Quint|The Hawk|Scroll\\.in|Millennium Post|
Assam Tribune|Garhwal Post|Pioneer Edge|Daily Excelsior|LiveLaw|Bar and Bench|Law Trend|Inc42|Entrackr|YourStory|
TechCrunch|Devdiscourse|UniIndia|Social News XYZ|Indian Masterminds|Bollywood Hungama|Sacnilk|Pinkvilla|
Cricbuzz|ESPNcricinfo|Sportskeeda|Khel Now|ANI|PTI|IANS|UNI|Reuters|AFP|Associated Press|Bloomberg|
Al Jazeera|BBC|CNN|Gulf News|Washington Post|New York Times"""
HI = """अमर उजाला|दैनिक भास्कर|दैनिक जागरण|जागरण|हिंदुस्तान टाइम्स|लाइव हिंदुस्तान|टाइम्स ऑफ़? इंडिया|
टाइम्स ऑफ़ इंडिया|इकोनॉमिक टाइम्स|इंडियन एक्सप्रेस|नवभारत टाइम्स|नवभारत लाइव|प्रभात ख़बर|प्रभात खबर|पंजाब केसरी|
राजस्थान पत्रिका|नई ?दुनिया|हरिभूमि|लोकमत टाइम्स|फ़्री प्रेस जर्नल|फ्री प्रेस जर्नल|डेक्कन हेराल्ड|डेक्कन क्रॉनिकल|
तेलंगाना टुडे|बिज़नेस स्टैंडर्ड|बिजनेस स्टैंडर्ड|बिज़नेस टुडे|एनडीटीवी|इंडिया टीवी|इंडिया टुडे|आज तक (?:के मुताबिक़?|ने|की)|
एबीपी न्यूज़|ज़ी न्यूज़|न्यूज़18|न्यूज़24|टीवी9|ईटीवी भारत|ETV भारत|लल्लूराम|वनइंडिया|लेटेस्टली|नेशन ?प्रेस|
एशियानेट|द ट्रिब्यून|द स्टेट्समैन|द पायनियर|द वीक|द हिंदू|द प्रिंट|द हंस इंडिया|द हितवाद|द हॉक|गढ़वाल पोस्ट|
लाइवलॉ|लाइव लॉ|बार एंड बेंच|इंडियन मास्टरमाइंड्स|बॉलीवुड हंगामा|सैकनिल्क|एएनआई|पीटीआई|आईएएनएस|यूएनआई|
रॉयटर्स|एएफ़?पी|एसोसिएटेड प्रेस|ब्लूमबर्ग|अल जज़ीरा|बीबीसी"""


def _rx(names, before, after):
    return re.compile(before + "(?:" + names.replace("\n", "") + ")" + after)


NAMED = [_rx(EN, r"(?<![A-Za-z0-9])", r"(?![A-Za-z0-9])"),
         _rx(HI, r"(?<![\u0900-\u097F])", r"(?![\u0900-\u097F])")]


def named(text):
    """Outlet names found in one piece of text."""
    return [m.group(0) for rx in NAMED for m in rx.finditer(text)]


def texts(story):
    """Every reader-facing string of a draft or a published story (sources and photo credits are left out)."""
    if isinstance(story, list):                       # a briefs.json entry: [region, English, Hindi]
        yield from story[1:]
        return
    parts = [story] + [story[k] for k in ("hindi", "translation", "hi", "tr") if isinstance(story.get(k), dict)]
    for part in parts:
        for key in ("headline", "dek", "body", "h", "d", "b"):
            value = part.get(key) or []
            yield from [value] if isinstance(value, str) else value


def problems(story):
    """(outlet names, sentence) for each sentence that names an outlet."""
    for text in texts(story):
        for sentence in re.split(r"(?<=[.।?!])\s+", text):
            found = named(sentence)
            if found:
                yield found, sentence


def main(paths):
    count = 0
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for story in data if isinstance(data, list) else [data]:
            label = story[0] if isinstance(story, list) else story.get("headline") or story.get("id")
            for found, sentence in problems(story):
                count += 1
                print(f"{path}: {label}\n  names {', '.join(found)}: {sentence}")
    print(f"{count} sentence(s) name a news outlet" if count else "No outlet names in the story text")
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""The elections section: /elections/, a dashboard per state and a page per seat. Called by sitegen.build() on every publish.

Data (edit these, never the built pages):
  data/elections/elections.json          states, polling silence periods, address of the vote service
  data/elections/<state>/seats.json      seats, districts, past results
  data/elections/<state>/survey.json     written by pipeline/elections_import.py from a survey workbook
  data/elections/<state>/forecast.json   our own estimate, written by pipeline/elections_forecast.py; shown first, with the survey beside it
  data/elections/<state>/polls.json      published polls by other agencies, for a state without a survey of our own (elections_forecast_polls.py)
  data/elections/<state>/caste.json      caste percentages, seat by seat
  data/elections/<state>/map.json        seat outlines
Look and behaviour: site/elections/e.css and e.js. Text is written in both languages and html.en picks one."""
import datetime as dt
import json
import os

import sitegen
from sitegen import SITE, esc
from states import BY_KEY, HI_NAME

DATA = os.path.join(sitegen.ROOT, "data", "elections")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
# code: (English, Hindi, colour, side). Sides follow the line-up of December 2026, for every year shown.
PARTIES = {
    "BJP": ("BJP", "भाजपा", "#ee7d11", "NDA"), "AD(S)": ("Apna Dal (S)", "अपना दल (एस)", "#c98a2b", "NDA"),
    "RLD": ("RLD", "रालोद", "#a8872c", "NDA"), "SBSP": ("SBSP", "सुभासपा", "#d1a500", "NDA"),
    "NISHAD": ("NISHAD Party", "निषाद पार्टी", "#b5651d", "NDA"),
    "SP": ("Samajwadi Party", "समाजवादी पार्टी", "#a80f1e", "PDA"), "INC": ("Congress", "कांग्रेस", "#2b8fc4", "PDA"),
    "BSP": ("BSP", "बसपा", "#3b62d6", "BSP"), "ASP": ("ASP (Kanshi Ram)", "आसपा (कांशीराम)", "#5b7fb0", "OTH"),
    "AIMIM": ("AIMIM", "एआईएमआईएम", "#3f8f83", "OTH"), "JDL": ("Jansatta Dal (L)", "जनसत्ता दल (एल)", "#b03a8c", "OTH"),
    "AD(K)": ("Apna Dal (K)", "अपना दल (के)", "#8a7f6a", "OTH"), "IND": ("Independent", "निर्दलीय", "#8a7f8f", "OTH"),
    "JD(U)": ("JD(U)", "जदयू", "#4d8a57", "OTH"), "OTH": ("Others", "अन्य", "#8a8398", "OTH"),
    "AAP": ("AAP", "AAP", "#1c56c4", "AAP"), "SAD": ("Akali Dal", "अकाली दल", "#e2700a", "NDA"),
    "PLC": ("Punjab Lok Congress", "पंजाब लोक कांग्रेस", "#c98a2b", "NDA"), "SADS": ("SAD (Sanyukt)", "अकाली दल (संयुक्त)", "#c98a2b", "NDA"),
    "SADA": ("SAD (Amritsar)", "अकाली दल (अमृतसर)", "#8a7f6a", "OTH"), "LIP": ("Lok Insaaf Party", "लोक इंसाफ़ पार्टी", "#8a7f8f", "OTH"),
    "PAN": ("Waris Punjab De", "वारिस पंजाब दे", "#7a2f6b", "PAN"), "INDP": ("Independent", "निर्दलीय", "#7a2f6b", "PAN"),
    "UKD": ("Uttarakhand Kranti Dal", "उत्तराखंड क्रांति दल", "#7a2f6b", "UKD"), "UJP": ("Uttarakhand Janekta Party", "उत्तराखंड जनएकता पार्टी", "#8a7f6a", "OTH"),
    "MGP": ("MGP", "MGP", "#c98a2b", "NDA"), "GFP": ("Goa Forward Party", "गोवा फ़ॉरवर्ड पार्टी", "#4d8a57", "INC"), "RGP": ("Revolutionary Goans", "रिवॉल्यूशनरी गोअन्स", "#b0413e", "INC"),
    "AITC": ("Trinamool Congress", "तृणमूल कांग्रेस", "#5b7fb0", "OTH"), "NCP": ("NCP", "एनसीपी", "#5b7fb0", "OTH"), "UGP": ("United Goans Party", "यूनाइटेड गोअन्स पार्टी", "#8a7f6a", "OTH"),
    "GSM": ("Goa Suraksha Manch", "गोवा सुरक्षा मंच", "#8a7f6a", "OTH"), "NPP": ("NPP", "एनपीपी", "#7a4fb5", "NPP"), "NPF": ("Naga People's Front", "नगा पीपुल्स फ़्रंट", "#2f7d5b", "NPF"),
    "KPA": ("Kuki People's Alliance", "कुकी पीपुल्स अलायंस", "#a8324f", "KPA"), "NEINDP": ("NEIDP", "एनईआईडीपी", "#8a7f6a", "OTH"), "LJP": ("LJP", "लोजपा", "#5b7fb0", "OTH"), "RPI(A)": ("RPI (Athawale)", "आरपीआई (आठवले)", "#5b7fb0", "OTH")}
DRAWN = ("BJP", "SP", "BSP", "INC", "RLD", "AD(S)", "SBSP", "NISHAD", "JDL", "ASP", "AIMIM", "AAP", "SAD", "PAN", "UKD", "MGP", "GFP", "RGP", "NPP", "NPF")
PICTURES = ("BJP", "SP", "INC", "AAP", "SAD", "PAN")   # drawn in full colour in symbols.svg; the others are white on the party's colour
# The line-up of each state. sides: key: (English, Hindi, who is in it in English and Hindi, party whose symbol and colour it wears). main: the sides that can
# win the state. order: left to right in the charts. of, col: where a party's side or colour differs from PARTIES. vote: the readers' choices, the same as in
# poll-worker/src/index.js. note: shown under the maps of past results.
LINEUPS = {
    "uttar-pradesh": {
        "sides": {"NDA": ("NDA", "NDA", "BJP and allies", "भाजपा और साथी दल", "BJP"), "PDA": ("PDA", "PDA", "SP and Congress", "सपा और कांग्रेस", "SP"), "BSP": ("BSP", "बसपा", "", "", "BSP")},
        "main": ("NDA", "PDA"), "order": ("NDA", "OTH", "BSP", "PDA"), "of": {}, "col": {},
        "vote": (("NDA", "NDA <em>भाजपा और साथी</em>", "NDA <em>BJP and allies</em>"), ("PDA", "PDA <em>सपा और कांग्रेस</em>", "PDA <em>SP and Congress</em>"), ("BSP", "बसपा", "BSP"), ("OTH", "कोई और", "Someone else")),
        "caste": "Muslim", "note": {"a": ("आज के गठबंधन के हिसाब से। 2022 में रालोद और सुभासपा सपा के साथ थे।", "Coloured by today's alliances. In 2022 RLD and SBSP were with SP.")}},
    "punjab": {
        "sides": {"AAP": ("AAP", "AAP", "Aam Aadmi Party", "आम आदमी पार्टी", "AAP"), "INC": ("Congress", "कांग्रेस", "", "", "INC"),
                  "NDA": ("SAD-BJP", "अकाली-भाजपा", "Akali Dal and BJP", "अकाली दल और भाजपा", "SAD"), "PAN": ("Waris Punjab De", "वारिस पंजाब दे", "", "", "PAN")},
        "main": ("AAP", "NDA", "INC"), "order": ("AAP", "INC", "PAN", "OTH", "NDA"), "of": {"INC": "INC", "BSP": "OTH"}, "col": {"INC": "#23a08a"},
        "vote": (("AAP", "AAP <em>आम आदमी पार्टी</em>", "AAP <em>Aam Aadmi Party</em>"), ("INC", "कांग्रेस", "Congress"), ("NDA", "अकाली-भाजपा", "SAD-BJP"), ("PAN", "वारिस पंजाब दे", "Waris Punjab De"), ("OTH", "कोई और", "Someone else")),
        "projected": True,   # the headline is the average of the simulated elections, not a count of leads; thin leads are given to nobody
        "caste": "Jatt Sikh", "castes": 24, "cap": "l",   # castes: how many the map keeps per seat; cap: where the map has room for the tally
        "note": {"a": ("आज के गठबंधन के हिसाब से। 2022 में अकाली दल और भाजपा अलग-अलग लड़े थे।", "Coloured by today's alliances. In 2022 the Akali Dal and BJP fought separately."),
                 "l": ("2024 में अकाली दल और भाजपा अलग-अलग लड़े थे। वारिस पंजाब दे के रंग में वे सीटें हैं जहां अमृतपाल सिंह या सरबजीत सिंह खालसा निर्दलीय लड़कर आगे रहे।", "In 2024 the Akali Dal and BJP fought separately. The Waris Punjab De colour marks seats led by Amritpal Singh or Sarabjeet Singh Khalsa, who stood as independents.")}},
    "uttarakhand": {
        "sides": {"BJP": ("BJP", "भाजपा", "", "", "BJP"), "INC": ("Congress", "कांग्रेस", "", "", "INC"), "UKD": ("UKD", "यूकेडी", "Uttarakhand Kranti Dal", "उत्तराखंड क्रांति दल", "UKD")},
        "main": ("BJP", "INC"), "order": ("BJP", "OTH", "UKD", "INC"), "of": {"BJP": "BJP", "INC": "INC", "BSP": "OTH"}, "col": {"INC": "#23a08a"},
        "vote": (("BJP", "भाजपा", "BJP"), ("INC", "कांग्रेस", "Congress"), ("UKD", "यूकेडी <em>उत्तराखंड क्रांति दल</em>", "UKD <em>Uttarakhand Kranti Dal</em>"), ("BSP", "बसपा", "BSP"), ("OTH", "कोई और", "Someone else")),
        "projected": True, "caste": "", "cap": "t", "note": {}},
    "goa": {
        "sides": {"NDA": ("BJP-MGP", "भाजपा-MGP", "BJP and MGP", "भाजपा और महाराष्ट्रवादी गोमांतक पार्टी", "BJP"), "INC": ("Congress alliance", "कांग्रेस गठबंधन", "Congress, Goa Forward and RGP", "कांग्रेस, गोवा फ़ॉरवर्ड और RGP", "INC"), "AAP": ("AAP", "AAP", "Aam Aadmi Party", "आम आदमी पार्टी", "AAP")},
        "main": ("NDA", "INC"), "order": ("NDA", "OTH", "AAP", "INC"), "of": {"INC": "INC"}, "col": {"INC": "#23a08a"},
        "vote": (("NDA", "भाजपा-MGP", "BJP-MGP"), ("INC", "कांग्रेस गठबंधन <em>कांग्रेस, गोवा फ़ॉरवर्ड, RGP</em>", "Congress alliance <em>Congress, Goa Forward, RGP</em>"), ("AAP", "AAP <em>आम आदमी पार्टी</em>", "AAP <em>Aam Aadmi Party</em>"), ("OTH", "कोई और", "Someone else")),
        "projected": True, "caste": "", "cap": "t",
        "note": {"a": ("आज के गठबंधन के हिसाब से। 2022 में MGP तृणमूल कांग्रेस के साथ थी, और RGP अलग लड़ी थी।", "Coloured by today's alliances. In 2022 the MGP was with the Trinamool Congress, and RGP fought alone."),
                 "b": ("आज के गठबंधन के हिसाब से। 2017 में भाजपा, MGP, कांग्रेस और गोवा फ़ॉरवर्ड अलग-अलग लड़े थे।", "Coloured by today's alliances. In 2017 the BJP, MGP, Congress and Goa Forward all fought separately."),
                 "l": ("2024 में RGP कांग्रेस से अलग लड़ी थी।", "In 2024 RGP fought separately from Congress.")}},
    "manipur": {      # no published poll, so no forecast: every party stands for itself
        "sides": {"BJP": ("BJP", "भाजपा", "", "", "BJP"), "INC": ("Congress", "कांग्रेस", "", "", "INC"), "NPP": ("NPP", "एनपीपी", "National People's Party", "नेशनल पीपुल्स पार्टी", "NPP"),
                  "NPF": ("NPF", "एनपीएफ़", "Naga People's Front", "नगा पीपुल्स फ़्रंट", "NPF"), "JD(U)": ("JD(U)", "जदयू", "", "", "JD(U)"), "KPA": ("KPA", "केपीए", "Kuki People's Alliance", "कुकी पीपुल्स अलायंस", "KPA")},
        "main": ("BJP", "INC"), "order": ("BJP", "NPP", "NPF", "JD(U)", "KPA", "OTH", "INC"), "of": {"BJP": "BJP", "INC": "INC", "JD(U)": "JD(U)"}, "col": {"JD(U)": "#a8872c"},
        "vote": (("BJP", "भाजपा", "BJP"), ("INC", "कांग्रेस", "Congress"), ("NPP", "एनपीपी", "NPP"), ("NPF", "एनपीएफ़", "NPF"), ("KPA", "केपीए", "KPA"), ("OTH", "कोई और", "Someone else")),
        "caste": "", "cap": "l", "note": {"l": ("2024 के लोकसभा चुनाव में भाजपा ने आउटर मणिपुर सीट पर उम्मीदवार नहीं उतारा था और एनपीएफ़ का साथ दिया था।", "In the 2024 Lok Sabha election the BJP did not field a candidate in Outer Manipur and backed the NPF.")}}}
# What the method section says about each state whose forecast comes from published polls. Every value is (Hindi, English).
SAY = {
    "punjab": {
        "since": ("सितंबर 2026", "September 2026"),
        "polls": ("ज़्यादातर एजेंसियों ने यह नहीं बताया कि कितने लोगों से बात की, इसलिए उसका वज़न में हिसाब नहीं है। अकाली-भाजपा गठबंधन के बाद का सिर्फ़ एक सर्वे है, इसलिए गठबंधन का असर अभी साफ़ नहीं है।", "Most agencies did not say how many people they interviewed, so that plays no part. Only one poll was taken after the SAD-BJP alliance, so the effect of the alliance is not clear yet."),
        "carry": ("इस फ़र्क़ का एक हिस्सा ही आगे जोड़ा गया, क्योंकि पंजाब की सीटें बहुत बदलती हैं: 2017 और 2019 के नतीजे 2022 के बारे में कम ही बता पाते थे।", "Only part of that gap is carried forward, because Punjab's seats change a lot: the 2017 and 2019 results said little about 2022."),
        "left": ("उम्मीदवार, दल बदलने वाले विधायक, उपचुनाव, जाति के आंकड़े और अकाली-भाजपा का सीट बंटवारा इसमें शामिल नहीं हैं। यह ग़लत भी हो सकता है।", "Candidates, legislators who changed parties, by-elections, caste figures and the SAD-BJP seat split are not part of it. It can be wrong."),
        "table": ("नवंबर के आख़िर में अकाली दल और भाजपा का गठबंधन हुआ; उससे पहले के सर्वे में दोनों के वोट जोड़े गए हैं।", "The Akali Dal and BJP joined hands in late November; for polls before that we added their votes together.")},
    "uttarakhand": {
        "since": ("जुलाई 2026", "July 2026"),
        "polls": ("जिन सर्वे ने सिर्फ़ सीटें बताईं, वोट प्रतिशत नहीं, वे इसमें नहीं हैं; उनमें भाजपा को 22 से 47 तक सीटें दी गई थीं, यानी एजेंसियों में बहुत मतभेद है। नवंबर का News18 सर्वे (भाजपा 53.4%, कांग्रेस 36.6%) भी शामिल नहीं है, क्योंकि वह 13 में से सिर्फ़ 7 ज़िलों में हुआ था। उसे जोड़ने पर भाजपा की अनुमानित सीटें 50 हो जातीं।", "Polls that gave only seats and no vote shares are not included; the agencies' seat figures for the BJP ran from 22 to 47, so they disagree widely. News18's November survey (BJP 53.4%, Congress 36.6%) is also left out because it covered only 7 of the 13 districts. With it, the BJP's projected seats would be 50."),
        "carry": ("इस फ़र्क़ का एक हिस्सा आगे जोड़ा गया। कितना, यह इससे तय हुआ कि 2017 और 2019 के नतीजे 2022 के बारे में कितना बता पाते थे।", "Part of that gap is carried forward. How much depends on how well the 2017 and 2019 results matched 2022."),
        "left": ("बसपा और निर्दलीय \"अन्य\" में हैं। हर सीट पर उनमें से सिर्फ़ 2022 का सबसे मज़बूत उम्मीदवार गिना गया है। नए उम्मीदवार, दल बदलने वाले विधायक और उपचुनाव इसमें शामिल नहीं हैं। यह ग़लत भी हो सकता है।", "BSP and independents are under \"Others\". In each seat only the strongest of them in 2022 is counted as able to win. New candidates, legislators who changed parties and by-elections are not part of it. It can be wrong."),
        "table": ("Vote Vibe के आंकड़ों में बाक़ी 16.5% में वे लोग भी हैं जिन्होंने तय नहीं किया था। यूकेडी का हिस्सा सिर्फ़ इसी सर्वे ने अलग से बताया।", "In Vote Vibe's figures the remaining 16.5% includes people who had not decided. It is the only one of these polls that gave a separate figure for UKD.")},
    "goa": {
        "since": ("सितंबर 2026", "September 2026"),
        "polls": ("कांग्रेस, गोवा फ़ॉरवर्ड और RGP का गठबंधन 27 दिसंबर को घोषित हुआ और तीनों सर्वे उससे पहले के हैं। हमने तीनों पार्टियों के वोट जोड़ दिए हैं, पर ज़रूरी नहीं कि सारे वोट साथ आएं।", "The alliance of Congress, Goa Forward and RGP was announced on 27 December, and all three polls came before it. We added the three parties' votes together, but not every voter may move with the alliance."),
        "carry": ("इस फ़र्क़ का बड़ा हिस्सा 2024 लोकसभा से लिया गया, क्योंकि गोवा में लोकसभा का वोट अगले विधानसभा चुनाव के बारे में ज़्यादा बता पाता था।", "Most of what is carried forward comes from the 2024 Lok Sabha vote, because in Goa the Lok Sabha vote said more about the next assembly election."),
        "left": ("गोवा की सीटें छोटी हैं और उम्मीदवार बहुत मायने रखता है। 2022 में AAP ने 2 और निर्दलीयों ने 3 सीटें जीती थीं; यह हिसाब ऐसे उम्मीदवारों को कम आंक सकता है। उम्मीदवार, दल बदलने वाले विधायक और सीटों का बंटवारा इसमें शामिल नहीं हैं। यह ग़लत भी हो सकता है।", "Goa's seats are small and the candidate matters a great deal. In 2022 AAP won 2 seats and independents 3; this method may underrate such candidates. Candidates, legislators who changed parties and the seat split are not part of it. It can be wrong."),
        "table": ("कांग्रेस गठबंधन में कांग्रेस, गोवा फ़ॉरवर्ड और RGP के वोट जोड़े गए हैं। Survey Sarva ने AAP और गोवा फ़ॉरवर्ड को साथ गिना था; हमने उन्हें Vote Vibe के अनुपात में बांटा है। Vote Vibe के आंकड़ों से तय न करने वाले हटा दिए गए हैं।", "For the Congress alliance we added Congress, Goa Forward and RGP. Survey Sarva counted AAP and Goa Forward together; we split them in the ratio Vote Vibe found. Undecided voters are taken out of Vote Vibe's figures.")}}
# Shown in place of a forecast where there is nothing to base one on.
NONE = {"manipur": ("मणिपुर के 2027 चुनाव पर अब तक हमें कोई प्रकाशित सर्वे नहीं मिला। 2022 के बाद राज्य में लंबी हिंसा, राष्ट्रपति शासन और विधायकों का दल बदलना देखा गया, इसलिए सिर्फ़ पुराने नतीजों से अनुमान लगाना ठीक नहीं होगा। भरोसेमंद सर्वे आने पर अनुमान यहां जोड़ा जाएगा। तब तक हर सीट के पिछले नतीजे देखें और अपनी राय दें।",
                    "We have found no published poll for Manipur's 2027 election so far. Since 2022 the state has seen long violence, President's rule and legislators changing parties, so a forecast from past results alone would not be fair. We will add one when a trustworthy poll appears. Until then, see each seat's past results and tell us what you think.")}
# Notes on parties and past results in the method section.
ABOUT = {
    "punjab": (("अकाली-भाजपा में शिरोमणि अकाली दल और भाजपा हैं, जिनका गठबंधन नवंबर 2026 में हुआ। कांग्रेस और AAP अलग-अलग लड़ रहे हैं। वारिस पंजाब दे को चुनाव आयोग से मान्यता अभी नहीं मिली है।", "SAD-BJP is the Shiromani Akali Dal and BJP, who joined hands in November 2026. Congress and AAP are fighting separately. Waris Punjab De has not been registered by the Election Commission so far."),),
    "uttarakhand": (("भाजपा और कांग्रेस अलग-अलग मैदान में हैं। यूकेडी ने दिसंबर में सभी 70 सीटों पर उम्मीदवार घोषित किए, इसलिए उसे कांग्रेस से अलग रखा गया है।", "The BJP and Congress are the two main rivals. UKD named candidates for all 70 seats in December, so it is counted separately from Congress."),),
    "goa": (("भाजपा और MGP सरकार में साथ हैं। कांग्रेस, गोवा फ़ॉरवर्ड और RGP का गठबंधन दिसंबर 2026 में हुआ; सीटों का बंटवारा अभी घोषित नहीं है। AAP अलग लड़ रही है। गठबंधन बदले तो यह हिसाब भी बदलेगा।", "The BJP and MGP are together in government. Congress, Goa Forward and RGP formed an alliance in December 2026; the seat split has not been announced. AAP is fighting separately. If the alliances change, this will change too."),),
    "manipur": (("आकलन Newswalas की अपनी राय है। यह पिछले नतीजों, पार्टियों और सरकार के बयानों और 30 दिसंबर 2026 तक की ख़बरों पर आधारित है। सीटों का अनुमान नहीं दिया गया है, क्योंकि हमें कोई प्रकाशित सर्वे नहीं मिला। नक़्शे में हर पार्टी अपने रंग में है, गठबंधन के हिसाब से नहीं।", "The assessment is Newswalas's own judgement, based on past results, statements by parties and the government, and news reports up to 30 December 2026. There is no seat forecast because we found no published poll. On the map every party has its own colour, not that of an alliance."),
                ("ज़िलों के नाम 2022 के चुनाव रिकॉर्ड के हिसाब से हैं।", "Districts are named as in the 2022 election records."))}
SIDES, LINE = {}, {}


def lineup(state):
    """Every page is written for one state's line-up; call this before writing it."""
    global SIDES, LINE
    LINE = LINEUPS[state]
    SIDES = LINE["sides"]
    LINE["say"] = SAY.get(state)
    LINE["adjust"] = (load(state, "polls.json") or {}).get("adjust")      # the editor's change to the poll average, always disclosed


CALLS = {"safe": ("Strong lead", "मज़बूत बढ़त"), "likely": ("Clear lead", "साफ़ बढ़त"), "lean": ("Slight lead", "हल्की बढ़त"), "tossup": ("Too close to call", "कांटे की टक्कर")}
SOLO = ("ASP", "AIMIM", "JDL", "AD(K)", "OTH")   # Uttar Pradesh parties that stand alone


def bi(hi, en):
    return f'<span class="h">{hi}</span><span class="e" lang="en">{en}</span>'


def colour(party):
    return LINE["col"].get(party) or PARTIES[party][2]


def sym(party, cls=""):
    """A party's symbol on its colour. Parties without a drawing get their initial."""
    hi, col = PARTIES[party][1], colour(party)
    key = "".join(c for c in party if c.isalpha())
    if party not in DRAWN:
        return f'<i class="sym {cls}" style="--p:{col}" aria-hidden="true">{esc(hi[0])}</i>'
    return f'<i class="sym{" pic" * (party in PICTURES)} {cls}" style="--p:{col}" aria-hidden="true"><svg><use href="/elections/symbols.svg#{key}"/></svg></i>'


def num(n):
    """Indian grouping: 4,26,242"""
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(parts) + "," + tail


def call(margin):
    return "safe" if margin > 10 else "likely" if margin > 5 else "lean" if margin > 3 else "tossup"


def reading(entry):
    """What the survey says in one seat: a share for each side, the leader, the runner-up and the gap."""
    v = entry["v"]
    sides = {"NDA": 0, "PDA": 0, "BSP": v.get("BSP", 0), **{k: v.get(k, 0) for k in SOLO}}
    for p, x in v.items():
        if PARTIES[p][3] in ("NDA", "PDA"):
            sides[PARTIES[p][3]] += x
    order = sorted(sides, key=lambda k: -sides[k])
    m = sides[order[0]] - sides[order[1]]
    return {"sides": {k: round(x, 1) for k, x in sides.items()}, "lead": order[0], "second": order[1], "margin": round(m, 1), "call": call(m)}


def forecast_reading(x):
    """The same for a seat in forecast.json, whose shares are already added up by side."""
    sides = {**{k: 0 for k in SIDES}, **x["v"]}
    rank = {**sides, "OTH": x["o"]} if "o" in x else sides      # others are many; "o" is the strongest of them, the one that can win
    order = sorted(rank, key=lambda k: -rank[k])
    m = rank[order[0]] - rank[order[1]]
    return {"sides": sides, "lead": order[0], "second": order[1], "margin": round(m, 1), "call": call(m), "chance": x["c"].get(order[0])}


def side_of(party):
    return LINE["of"].get(party) or PARTIES[party][3]


def side_name(k):
    return (SIDES[k][1], SIDES[k][0]) if k in SIDES else (PARTIES[k][1], PARTIES[k][0])


def side_sym(k, cls=""):
    return sym(SIDES[k][4] if k in SIDES else k, cls)


def side_col(k):
    return colour(SIDES[k][4] if k in SIDES else k)


def in_silence(periods, now=None):
    now = now or dt.datetime.now(IST)
    return any(dt.datetime.fromisoformat(a) <= now <= dt.datetime.fromisoformat(b) for a, b in periods)


def load(state, name):
    p = os.path.join(DATA, state, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def write(rel, text):
    p = os.path.join(SITE, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)


def page(title, desc, url, inner, attrs="", crumbs=()):
    trail = "".join(f'<a href="{u}">{t}</a><b aria-hidden="true">›</b>' for u, t in crumbs)
    return f"""<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} | Newswalas</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{esc(url)}"><meta property="og:image" content="{esc(BASE)}brand/og-default.jpg">
<link rel="canonical" href="{esc(url)}">
<link href="https://fonts.googleapis.com/css2?family=Mukta:wght@400;600;700;800&family=Poppins:wght@700;800&display=swap" rel="stylesheet">
<link rel="icon" type="image/png" href="/brand/favicon-64.png"><meta name="theme-color" content="#091b44">
<link rel="stylesheet" href="/elections/e.css?v={VER['e.css']}">
<script>try{{if(localStorage.getItem("rn-lang")==="en")document.documentElement.className="en"}}catch(e){{}}
if("IntersectionObserver"in window&&matchMedia("(prefers-reduced-motion:no-preference)").matches){{document.documentElement.classList.add("mo");setTimeout(function(){{if(!window.nwMove)document.documentElement.classList.remove("mo")}},4000)}}</script>
</head>
<body {attrs}>
<header class="top"><div class="w"><a class="logo" href="/"><img class="lm" src="/brand/logo-mark.png" alt="" width="62" height="38"><img class="lw" src="/brand/logo-word-dark.png" alt="Newswalas" width="197" height="21"></a>
<div class="lang" role="group" aria-label="Language"><button type="button" data-lang="hi" lang="hi">हिं</button><button type="button" data-lang="en" lang="en">EN</button></div></div></header>
<main class="w">
{f'<nav class="crumb" aria-label="Breadcrumb">{trail}</nav>' if trail else ''}
{inner}
</main>
<footer><div class="w"><a href="/">{bi("होम", "Home")}</a><a href="/elections/">{bi("चुनाव", "Elections")}</a><a href="/editorial-standards.html">{bi("संपादकीय मानक", "Editorial standards")}</a><a href="/corrections.html">{bi("सुधार और शिकायत", "Corrections")}</a><a href="/privacy.html">{bi("गोपनीयता नीति", "Privacy")}</a><a href="/contact.html">{bi("संपर्क", "Contact")}</a>
<p>{bi("चुनाव चिह्नों के चित्र प्रतीक के तौर पर हैं: game-icons.net (CC BY 3.0), Material Design Icons और Fluent Emoji से। नक़्शे की सीमाएं: DataMeet (CC BY 2.5 IN), सांकेतिक।", "Party symbols are illustrative drawings from game-icons.net (CC BY 3.0), Material Design Icons and Fluent Emoji. Map outlines: DataMeet (CC BY 2.5 IN), indicative only.")}</p></div></footer>
{sitegen.BNAV}
<script src="/listen.js"></script>
<script src="/elections/e.js?v={VER['e.js']}"></script>
</body>
</html>
"""


BASE, VER = "", {}


def bars(items, cls=""):
    """Labelled horizontal bars. items: (symbol html, name html, value, colour, note html)"""
    return f'<ul class="bars {cls}">' + "".join(
        f'<li>{s}<span class="nm">{n}</span><span class="tr"><i style="width:{min(v, 100):.1f}%;--p:{c}"></i></span><b>{v:.1f}%</b>{f"<small>{t}</small>" if t else ""}</li>'
        for s, n, v, c, t in items) + "</ul>"


def party_name(p):
    return bi(PARTIES[p][1], PARTIES[p][0])


QUIET = lambda: '<p class="quiet">' + bi("मतदान से पहले के 48 घंटे चल रहे हैं। चुनाव क़ानून के तहत इस दौरान सर्वे और पाठकों की राय नहीं दिखाई जाती।",
                                         "This is the 48-hour period before polling closes. Election law does not allow surveys or reader polls to be shown now.") + "</p>"


def side_bars(r, cls="big"):
    sides = [(k, x) for k, x in sorted(r["sides"].items(), key=lambda t: -t[1]) if x >= 0.5 or k in SIDES]
    return bars([(side_sym(k), bi(*side_name(k)) + (f' <em>{bi(SIDES[k][3], SIDES[k][2])}</em>' if k in SIDES and SIDES[k][2] else ""), x, side_col(k), "") for k, x in sides], cls)


def forecast_block(state, f, sv):
    r, q = forecast_reading(f), reading(sv) if sv else None
    hi, en = side_name(r["lead"])
    shi, sen = side_name(r["second"])
    chi, cen = CALLS[r["call"]][1], CALLS[r["call"]][0]
    close, gap = r["call"] == "tossup", f'{r["margin"]:.1f}'
    if close:
        head = bi(chi, cen)
        sub = bi(f"{hi} और {shi} बराबरी पर", f"{en} and {sen} are level") if r["margin"] < 0.1 else bi(f"{hi} सिर्फ़ {gap} अंक आगे, {shi} पीछे", f"{en} just {gap} points ahead of {sen}")
        if LINE.get("projected"):
            sub = bi(f"{hi} और {shi} में सिर्फ़ {gap} अंक का फ़र्क़", f"Only {gap} points between {en} and {sen}")
    else:
        head, sub = bi(f"{hi} आगे", f"{en} ahead"), bi(f"{chi} · {shi} से {gap} अंक ज़्यादा", f"{cen} · {gap} points over {sen}")
    even = close and LINE.get("projected")
    out = (f'<div class="svy"><div class="verdict{" close" if close else ""}" style="--p:{"#8a8398" if even else side_col(r["lead"])}">{EVEN("xl") if even else side_sym(r["lead"], "xl")}<div><p>{bi("Newswalas का अनुमान", "Newswalas prediction")}</p>'
           f'<h2>{head}</h2><p class="call">{sub}</p></div></div>')
    if r["chance"]:
        c = min(95, r["chance"])
        d = f["c"].get(r["second"], 0)
        out += (f'<p class="odds">{bi(f"जीतने की संभावना: {hi} <b>{c}%</b>, {shi} <b>{d}%</b>", f"Chance of winning: {en} <b>{c}%</b>, {sen} <b>{d}%</b>")}</p>' if even else
                f'<p class="odds">{bi(f"{hi} के जीतने की संभावना <b>{c}%</b>", f"{en} has a <b>{c}%</b> chance of winning")}</p>')
    if q and q["lead"] != r["lead"]:
        shi2, sen2 = side_name(q["lead"])
        out += f'<p class="note">{bi(f"सर्वे में यहां {shi2} आगे है। पुराने नतीजे और इलाक़े का रुख़ जोड़ने पर {hi} आगे निकलता है।", f"The survey has {sen2} ahead here. Adding past results and the trend in the region puts {en} in front.")}</p>'
    if "o" in f and "OTH" in (r["lead"], r["second"]):
        out += f'<p class="note">{bi(f"अन्य में कई उम्मीदवार हैं। तुलना उनमें सबसे मज़बूत से की गई है, जिसका अनुमानित हिस्सा {f["o"]:.1f}% है। यह 2022 के नतीजे से निकला है।", f"Others are several candidates. We compare with the strongest of them, who is put at {f['o']:.1f}%, based on the 2022 result.")}</p>'
    what = (bi("यह हमारा अपना अनुमान है, सर्वे नहीं। इसमें सर्वे, पिछले नतीजे और इलाक़े का रुख़ शामिल है।", "This is our own estimate, not a survey. It combines the survey, past results and the trend in the region.") if q else
            bi("यह हमारा अपना अनुमान है। इस सीट पर हमने सर्वे नहीं किया है। यह यहां के पिछले नतीजों और राज्य के प्रकाशित सर्वे से निकला है, इसलिए असली नतीजा काफ़ी अलग हो सकता है।", "This is our own estimate. We have not surveyed this seat. It comes from past results here and published statewide polls, so the real result could be quite different."))
    if LINE.get("adjust"):
        what += bi(" राज्य के वोट में हमारी अपनी राय से किया गया बदलाव भी शामिल है।", " The statewide vote also includes a change based on our own judgement.")
    return out + (f'{side_bars(r)}<p class="fine">{what} '
                  f'<a href="/elections/{state}/#method">{bi("तरीक़ा पढ़ें", "How we did it")}</a></p></div>{QUIET()}')


def survey_block(s, sv, cuts, date, beside=False):
    """The survey as it came. beside: the forecast stands above it and carries the verdict."""
    if not sv:
        return QUIET()
    r = reading(sv)
    hi, en = side_name(r["lead"])
    shi, sen = side_name(r["second"])
    chi, cen = CALLS[r["call"]][1], CALLS[r["call"]][0]
    close = r["call"] == "tossup"
    gap = f'{r["margin"]:.1f}'
    even = bi(f"{hi} और {shi} बराबरी पर", f"{en} and {sen} are level")
    verdict = (f'<div class="verdict{" close" if close else ""}" style="--p:{side_col(r["lead"])}">{side_sym(r["lead"], "xl")}<div><p>{bi("Newswalas का सर्वे", "Newswalas survey")}</p>'
               + (f'<h2>{bi(chi, cen)}</h2><p class="call">{even if r["margin"] < 0.1 else bi(f"{hi} सिर्फ़ {gap} अंक आगे, {shi} पीछे", f"{en} just {gap} points ahead of {sen}")}</p></div></div>' if close else
                  f'<h2>{bi(f"{hi} आगे", f"{en} ahead")}</h2><p class="call">{bi(f"{chi} · {shi} से {gap} अंक ज़्यादा", f"{cen} · {gap} points over {sen}")}</p></div></div>'))
    if close:
        verdict += "<p class='fine'>" + bi("3 अंक या उससे कम का फ़र्क़ सर्वे की ग़लती की गुंजाइश के भीतर है। यह सीट किसी की भी हो सकती है।", "A gap of 3 points or less is within the survey's margin of error. This seat could go either way.") + "</p>"
    if beside:
        verdict = f'<h2>{bi("सर्वे में क्या निकला", "What the survey found")}</h2><p class="lead">' + (even if r["margin"] < 0.1 else bi(f"{hi} {gap} अंक आगे, {shi} पीछे", f"{en} {gap} points ahead of {sen}")) + "</p>"
    top = side_bars(r)
    pl = [(p, x) for p, x in sorted(sv["v"].items(), key=lambda t: -t[1]) if x >= 0.05]
    parties = bars([(sym(p, "sm"), party_name(p), x, colour(p), "") for p, x in pl])
    slices = ""
    for name, seats in cuts.items():
        g = seats.get(str(s["no"]))
        if g:
            hn = {"Gender": "महिला और पुरुष", "Age": "उम्र", "Caste": "जाति"}.get(name, name)
            rows = ""
            for label, n, v in g:
                q = reading({"v": v})["sides"]
                seg = "".join(f'<i style="flex:{q[k]};--p:{side_col(k)}" title="{esc(side_name(k)[1])} {q[k]:.0f}%">{round(q[k]) if q[k] >= 8 else ""}</i>' for k in q if q[k] >= 0.5)
                rows += f'<li><span>{esc(label)}</span><span class="stack">{seg}</span><small>{num(n)}</small></li>'
            slices += f'<h3>{bi(hn, esc(name))}</h3><ul class="cuts">{rows}</ul>'
    n = num(sv["n"])
    return (f'<div class="svy">{verdict}{"" if beside else f"<h3>{bi('किसे कितने वोट', 'Who gets how much')}</h3>"}{top}'
            f'<details><summary>{bi("पार्टी के हिसाब से देखें", "See it party by party")}</summary>{parties}</details>{slices}'
            f'<p class="fine">{bi(f"सर्वे: {date[0]}, {n} लोगों से बातचीत। {sv["u"]:.1f}% ने अभी तय नहीं किया; ऊपर के आंकड़े बाक़ी लोगों के हैं।", f"Survey: {date[1]}, {n} interviews. {sv["u"]:.1f}% were undecided; the shares above leave them out.")}</p></div>{"" if beside else QUIET()}')


def past_block(s):
    out = ""
    a = s["r22"]
    (w, wp, wv), (r, rp, rv) = a["top"]
    pol = a["polled"]
    rest = max(0, 100 - (wv + rv) / pol * 100)
    rows = bars([(sym(wp), f'{esc(w)} <em>{party_name(wp)}</em>', wv / pol * 100, colour(wp), bi(f"{num(wv)} वोट", f"{num(wv)} votes")),
                 (sym(rp), f'{esc(r)} <em>{party_name(rp)}</em>', rv / pol * 100, colour(rp), bi(f"{num(rv)} वोट", f"{num(rv)} votes")),
                 (sym("OTH"), bi("बाक़ी सब", "All others"), rest, PARTIES["OTH"][2], "")], "big")
    turn = f' · {bi(f"मतदान {a["turnout"]:.1f}%", f"turnout {a["turnout"]:.1f}%")}' if a.get("turnout") else ""
    out += f'<div class="yr"><h3>2022 {bi("विधानसभा", "Assembly")}</h3><p class="fine">{bi(f"जीत का अंतर {num(wv - rv)} वोट", f"Won by {num(wv - rv)} votes")}{turn}</p>{rows}</div>'
    b = s.get("by")
    if b and "top" in b:
        out += (f'<div class="yr"><h3>{b["year"]} {bi("उपचुनाव", "By-election")}</h3><p class="fine">{bi(f"जीत का अंतर {num(b['top'][0][2] - b['top'][1][2])} वोट", f"Won by {num(b['top'][0][2] - b['top'][1][2])} votes")}</p>'
                + bars([(sym(p), f"{esc(n)} <em>{party_name(p)}</em>", v / b["polled"] * 100, colour(p), bi(f"{num(v)} वोट", f"{num(v)} votes")) for n, p, v in b["top"]], "big") + "</div>")
    elif b:
        out += (f'<div class="yr"><h3>{b["year"]} {bi("उपचुनाव", "By-election")}</h3><p class="win">{sym(b["party"])}<span>{esc(b["name"])} <em>{party_name(b["party"])}</em></span></p>'
                + (f'<p class="fine">{bi("यह सीट अभी खाली है।", "The seat is now vacant.")}</p>' if s.get("vacant") else "") + "</div>")
    elif s.get("vacant"):
        out += f'<div class="yr"><p class="fine">{bi("यह सीट अभी खाली है।", "The seat is now vacant.")}</p></div>'
    (w, wp, wv), (r, rp, rv) = s["r17"]["top"]
    m = max(wv, rv)
    line = lambda n, p, v: f'<li>{sym(p)}<span class="nm">{esc(n)} <em>{party_name(p)}</em></span><span class="tr"><i style="width:{v / m * 100:.1f}%;--p:{colour(p)}"></i></span><b>{num(v)}</b></li>'
    out += f'<div class="yr"><h3>2017 {bi("विधानसभा", "Assembly")}</h3><p class="fine">{bi(f"जीत का अंतर {num(wv - rv)} वोट", f"Won by {num(wv - rv)} votes")}</p><ul class="bars big votes">{line(w, wp, wv)}{line(r, rp, rv)}</ul></div>'
    return out


def ls_lead(s):
    """The side that led this assembly segment in the 2024 Lok Sabha election."""
    return s["ls24"].get("lead") or side_of(s["ls24"]["top"][0][1])


def ls_block(s, pc):
    l = s["ls24"]
    if "top" in l:
        body = bars([(sym(p), f"{esc(n)} <em>{party_name(p)}</em>", v / l["polled"] * 100, colour(p), bi(f"{num(v)} वोट", f"{num(v)} votes")) for n, p, v in l["top"]], "big")
        head = bi("इस विधानसभा क्षेत्र के वोट", "Votes in this assembly segment")
        head = f'<p class="fine">{head}</p>{body}'
    else:
        head = f"<p>{bi(f"इस विधानसभा क्षेत्र में {'अन्य' if l['lead'] == 'Others' else l['lead']} आगे रहा।", f"{'Others' if l['lead'] == 'Others' else l['lead']} led in this assembly segment.")}</p>"
    return f'<div class="yr"><h3>2024 {bi("लोकसभा", "Lok Sabha")}</h3>{head}<p class="win">{sym(l["party"])}<span>{bi(f"{pc} सांसद", f'{esc(s["pc"])} MP')}: {esc(l["mp"])} <em>{party_name(l["party"])}</em></span></p></div>'


def strip_block(s, r, own=False):
    """Who led here, election by election."""
    cells = [("2017", side_of(s["r17"]["top"][0][1]), s["r17"]["top"][0][1], ""), ("2022", side_of(s["r22"]["top"][0][1]), s["r22"]["top"][0][1], "")]
    L, t = ls_lead(s), s["ls24"].get("top")
    cells.append((bi("2024 लोकसभा", "2024 Lok Sabha"), L if L in SIDES else "OTH", t[0][1] if t else None, ""))
    if r:
        cells.append((bi("2027 अनुमान", "2027 forecast") if own else bi("2027 सर्वे", "2027 survey"), r["lead"], None, " svy"))
    out = ""
    even = bool(r and own and r["call"] == "tossup" and LINE.get("projected"))
    for y, k, p, c in cells:
        if c and even:
            out += f'<li class="svy">{EVEN()}<b>{bi("कड़ी टक्कर", "Too close")}</b><small>{y}</small></li>'
            continue
        nm = party_name(p) if p else (bi(*side_name(k)) if k != "OTH" else bi("अन्य", "Others"))
        out += f'<li class="{c.strip()}">{sym(p) if p else (side_sym(k) if k != "OTH" else sym("OTH"))}<b>{nm}</b><small>{y}</small></li>'
    return f'<ol class="strip">{out}</ol>'


def caste_block(l, C):
    head = f'<section class="card" id="caste"><h2>{bi("किस जाति के कितने लोग", "Caste and community share")}</h2>'
    note = '<p class="note">' + bi("ये अस्थायी आंकड़े हैं, जो हमें मिले फ़ीडबैक पर आधारित हैं। सीट के असली मतदाताओं की तस्वीर इससे अलग हो सकती है। यह कोई सरकारी या जनगणना का आंकड़ा नहीं है।",
                                  "These are tentative percentages based on feedback we have received. The actual voters in this seat may differ. They are not official or census figures.") + "</p>"
    if not l:
        return head + f'<p>{bi("इस सीट के आंकड़ों की जांच चल रही है।", "Figures for this seat are being checked.")}</p></section>'
    main = [x for x in l if x[0] != "Other"][:10]
    other = next((x[1] for x in l if x[0] == "Other"), 0)
    if other >= 25:
        note += '<p class="note">' + bi(f"इस सीट पर {other:.0f}% लोगों का समुदाय साफ़ दर्ज नहीं था। वे \"अन्य\" में हैं, इसलिए नीचे के आंकड़े अधूरे हैं।", f'In this seat the community of {other:.0f}% of people was not recorded. They are under "Other", so the figures below are incomplete.') + "</p>"
    tail = [x for x in l if x not in main]
    top = max(x[1] for x in main)
    row = lambda c, v: f'<li><span class="nm">{bi(C.get(c, c), esc(c))}</span><span class="tr"><i style="width:{v / top * 100:.1f}%"></i></span><b>{v:.1f}%</b></li>'
    more = f'<details><summary>{bi(f"बाक़ी {len(tail)} समुदाय", f"{len(tail)} more")}</summary><ul class="bars caste">{"".join(row(*x) for x in tail)}</ul></details>' if tail else ""
    return head + note + f'<ul class="bars caste">{"".join(row(*x) for x in main)}</ul>{more}</section>'


def vote_block(state, s, api):
    if not api:
        return ""
    opts = "".join(f'<button type="button" data-v="{v}">{side_sym(v, "lg")}<span>{bi(hi, en)}</span></button>' for v, hi, en in LINE["vote"])
    names = json.dumps({v: [hi.split(" <")[0], en.split(" <")[0], side_col(v)] for v, hi, en in LINE["vote"]}, ensure_ascii=False)
    return (f'<section class="card vote svy" id="vote" data-seat="{state}/{s["no"]}" data-names="{esc(names)}"><h2>{bi("आपके हिसाब से यहां कौन आगे है?", "Who do you think is ahead here?")}</h2>'
            f'<div class="opts n{len(LINE["vote"])}">{opts}</div><div class="res" aria-live="polite"></div>'
            f'<p class="fine">{bi("यह पाठकों की राय है, सर्वे नहीं। एक फ़ोन या कंप्यूटर से एक वोट गिना जाता है और आप उसे बदल सकते हैं।", "This is what readers think, not a survey. One vote is counted per phone or computer, and you can change it.")}</p></section>')


def seat_page(state, s, D, date, api, prev, nxt, near):
    N = D["seats"]["names"]
    dist, reg, pc = N["districts"][s["d"]], N["regions"][s["rg"]], N["pcs"][s["pc"]]
    sv = D["survey"]["seats"].get(str(s["no"])) if D["survey"] else None
    fc = D["forecast"]["seats"].get(str(s["no"])) if D["forecast"] else None
    r = forecast_reading(fc) if fc else reading(sv) if sv else None
    survey = "" if fc and not sv else survey_block(s, sv, D["survey"]["cuts"] if D["survey"] else {}, date, bool(fc))
    res = {"SC": bi("अनुसूचित जाति के लिए आरक्षित", "Reserved for Scheduled Castes"), "ST": bi("अनुसूचित जनजाति के लिए आरक्षित", "Reserved for Scheduled Tribes")}.get(s["res"], "")
    tags = [bi(f'सीट नंबर {s["no"]}', f'Seat {s["no"]}'), bi(f"ज़िला {dist}", f'{esc(s["d"])} district'), bi(f"लोकसभा {pc}", f'{esc(s["pc"])} Lok Sabha seat'), bi(reg[1], esc(reg[0]))] + ([res] if res else [])
    url = f"{BASE}elections/{state}/{s['slug']}"
    st_en, st_hi = BY_KEY[state][1], HI_NAME[state]
    inner = f"""<div class="shead"><div><h1>{bi(s["hi"], esc(s["en"]))}</h1><p class="tags">{"".join(f"<span>{t}</span>" for t in tags)}</p></div>{sharebar(f'{s["hi"]}: 2027 में कौन आगे?' if r else f'{s["hi"]} सीट: पिछले नतीजे और आपकी राय', url)}</div>
{strip_block(s, r, bool(fc))}
<div class="cols"><div>
{f'<section class="card">{forecast_block(state, fc, sv)}</section>' if fc else f'<section class="card">{survey}</section>' if sv or state not in NONE else f'<section class="card svy"><p class="fine">{bi("इस सीट का अनुमान नहीं दिया गया है, क्योंकि राज्य का कोई प्रकाशित सर्वे अब तक नहीं मिला।", "There is no forecast for this seat because we have found no published poll for the state so far.")}</p></section>'}
{vote_block(state, s, api)}
{f'<section class="card svy">{survey}</section>' if fc and sv else ""}
{caste_block(D["caste"].get(str(s["no"])), N["castes"]) if D["caste"] else ""}
</div><div>
<section class="card"><h2>{bi("पिछले नतीजे", "Past results")}</h2>{past_block(s)}
{ls_block(s, pc)}</section>
<section class="card"><h2>{bi("नक़्शे पर", "On the map")}</h2><div class="mini" data-map="{s["no"]}"></div>
<p class="near"><b>{bi(f"{dist} ज़िले की सीटें", f'Seats in {esc(s["d"])}')}</b>{"".join(f'<a href="/elections/{state}/{x["slug"]}">{bi(x["hi"], esc(x["en"]))}</a>' for x in near)}</p></section>
</div></div>
<nav class="pn"><a href="/elections/{state}/{prev["slug"]}">← {bi(prev["hi"], esc(prev["en"]))}</a><a href="/elections/{state}/">{bi("सभी सीटें", "All seats")}</a><a href="/elections/{state}/{nxt["slug"]}">{bi(nxt["hi"], esc(nxt["en"]))} →</a></nav>"""
    title = f'{s["hi"]} विधानसभा सीट 2027: कौन आगे, पिछले नतीजे' if r else f'{s["hi"]} विधानसभा सीट: पिछले नतीजे'
    desc = (f'{s["hi"]} ({s["en"]}) सीट, {dist}: 2027 का सर्वे, 2022 और 2017 के नतीजे, जातियों का अनुमान। {s["en"]} assembly seat, {st_en}: survey and past results.' if LINE is LINEUPS["uttar-pradesh"] else
            f'{s["hi"]} ({s["en"]}) सीट, {dist}: {"2027 का अनुमान, " if fc else ""}2022, 2017 और 2024 लोकसभा के नतीजे। {s["en"]} assembly seat, {st_en}: {"forecast and " if fc else ""}past results.')
    return page(title, desc, url, inner, body_attrs(state, D), [("/elections/", bi("चुनाव", "Elections")), (f"/elections/{state}/", bi(st_hi, st_en))])


def body_attrs(state, D):
    return f'data-state="{state}" data-v="{D["ver"]}" data-silence="{esc(json.dumps(D["cfg"]["silence"]))}" data-api="{esc(D["api"])}"'


def sharebar(text, url):
    from urllib.parse import quote
    return (f'<div class="share" data-u="{esc(url)}" data-t="{esc(text)}"><a class="wa" href="https://wa.me/?text={quote(text + chr(10) + url)}" target="_blank" rel="noopener">WhatsApp</a>'
            f'<button type="button" data-copy>{bi("लिंक कॉपी करें", "Copy link")}</button></div>')


def tally(D):
    out = {}
    for s in D["seats"]["seats"]:
        r = reading(D["survey"]["seats"][str(s["no"])])
        out[r["lead"]] = out.get(r["lead"], 0) + 1
    return out


def forecast_tally(D):
    out = {}
    for x in D["forecast"]["seats"].values():
        k = forecast_reading(x)["lead"]
        out[k] = out.get(k, 0) + 1
    return out


def headline(f):
    """The seats shown for a state: the projection where the line-up asks for it, or else the count of seats ahead."""
    return dict(f["expect"]) if LINE.get("projected") else forecast_tally({"forecast": f})


HEADLINE = lambda: bi("Newswalas का अनुमान: कितनी सीटें", "Newswalas prediction: projected seats") if LINE.get("projected") else bi("Newswalas का अनुमान: कितनी सीटों पर आगे", "Newswalas prediction: seats ahead")
EVEN = lambda cls="": f'<i class="sym {cls}" style="--p:#8a8398" aria-hidden="true">=</i>'      # stands for a seat that is too close to call


def forecast_share(D):
    if LINE.get("projected"):
        return dict(D["forecast"]["share"])
    t, w = {}, 0
    for s in D["seats"]["seats"]:
        q = s["r22"]["polled"]
        w += q
        for k, x in D["forecast"]["seats"][str(s["no"])]["v"].items():
            k = k if k in SIDES else "OTH"
            t[k] = t.get(k, 0) + x * q
    return {k: x / w for k, x in t.items()}


def polls_table(D):
    """The published polls behind a forecast made without a survey of our own."""
    keys = [k for k in LINE["order"] if k != "OTH"]
    keys = list(LINE["main"]) + [k for k in keys if k not in LINE["main"]]
    day = lambda x: dt.date.fromisoformat(x)
    rows = "".join(f'<tr><td><b>{esc(x["agency"])}</b><br><small>{bi(sitegen.hi_date(x["date"]), f"{day(x["date"]).day} {day(x["date"]):%b %Y}")}</small></td>' + "".join(f'<td class="r">{"–" if x["v"][k] is None else format(x["v"][k], ".1f") + "%"}</td>' for k in keys) + f'<td class="r opt">{w}%</td></tr>' for x, w in zip(D["polls"]["polls"], D["forecast"]["weights"]))
    adj, f = D["forecast"].get("adjust"), D["forecast"]
    sh = (f["polls"] if adj else f)["share"]
    mean = f'<tr><td><b>{bi("सर्वे का औसत", "Poll average") if adj else bi("औसत, जो हमने लिया", "Average we used")}</b></td>' + "".join(f'<td class="r"><b>{sh[k]:.1f}%</b></td>' for k in keys) + '<td class="r opt"><b>100%</b></td></tr>'
    extra = ""
    if adj:
        mean += (f'<tr><td><b>{bi("हमारा अपना बदलाव", "Our own change")}</b></td>' + "".join(f'<td class="r">{adj.get(k, 0):+g}</td>'.replace("-", "−") for k in keys) + '<td class="r opt"></td></tr>'
                 + f'<tr><td><b>{bi("अनुमान में लिया", "Used in the forecast")}</b></td>' + "".join(f'<td class="r"><b>{f["share"][k]:.1f}%</b></td>' for k in keys) + '<td class="r opt"></td></tr>')
        e = f["polls"]["expect"]
        seats = lambda i: ", ".join(f"{side_name(k)[i]} {e[k]}" for k in sorted(e, key=lambda k: -e[k]))
        extra = f'<p class="note">{bi(f"आख़िरी बदलाव Newswalas की अपनी राय है, किसी सर्वे में नहीं मिला। सिर्फ़ सर्वे के औसत से यही हिसाब देता: {seats(0)}।", f"The last step is Newswalas's own judgement and was not found in any poll. On the poll average alone the same method gives {seats(1)}.")}</p>'
    return (f'<section class="card svy" id="polls"><h2>{bi("दूसरी एजेंसियों के सर्वे", "Polls by other agencies")}</h2><div class="tw"><table class="cmp"><thead><tr><th></th>' + "".join(f'<th class="r">{bi(*side_name(k))}</th>' for k in keys)
            + f'<th class="r opt">{bi("वज़न", "Weight")}</th></tr></thead><tbody>{rows}{mean}</tbody></table></div>{extra}<p class="fine">{bi("नए सर्वे को ज़्यादा वज़न दिया गया है। ये सर्वे Newswalas के नहीं हैं और हमने इन्हें अलग से जांचा नहीं है। " + LINE["say"]["table"][0], "Newer polls count for more. These polls are not by Newswalas and we have not checked them independently. " + LINE["say"]["table"][1])}</p></section>')


def assessment(state, D):
    """Our reading of a state that has no poll to build a forecast on (assessment.json): the verdict, and the sections below it."""
    a, S = D["assessment"], D["seats"]["seats"]
    day = dt.date.fromisoformat(a["date"])
    head = (f'<p class="kick">{bi("Newswalas का आकलन", "Newswalas assessment")}</p><h2>{bi(*a["verdict"])}</h2>' + "".join(f"<p>{bi(*x)}</p>" for x in a["intro"])
            + f'<p class="note">{bi(*a["sure"])}</p><p class="fine">{bi(f"तारीख़: {sitegen.hi_date(a["date"])}", f"Dated {day.day} {day:%B %Y}")}</p>')
    keys = [x["p"] for x in a["parties"]]
    first = lambda s, y: s[y]["top"][0][1]
    rows = ""
    for rg, (en, hi) in D["seats"]["names"]["regions"].items():
        part = [s for s in S if s["rg"] == rg]
        for i, (y, h, e) in enumerate((("r17", "2017", "2017"), ("r22", "2022", "2022"), ("ls24", "2024 लोकसभा", "2024 Lok Sabha"))):
            n = [sum(first(s, y) == k for s in part) for k in keys]
            rows += (f'<tr><td>{f"<b>{bi(hi, en)}</b><br>" if not i else ""}{bi(h, e)}</td>' + "".join(f'<td class="r">{x or "–"}</td>' for x in n) + f'<td class="r">{len(part) - sum(n) or "–"}</td></tr>')
    table = (f'<div class="tw"><table class="cmp"><thead><tr><th></th>' + "".join(f'<th class="r">{bi(PARTIES[k][1] if len(PARTIES[k][1]) < 9 else k, k if k != "INC" else "Congress")}</th>' for k in keys) + f'<th class="r">{bi("बाक़ी", "Rest")}</th></tr></thead><tbody>{rows}</tbody></table></div>')
    gap = lambda s: s["r22"]["top"][0][2] - s["r22"]["top"][1][2]
    close = sorted(S, key=gap)
    thin = sum(gap(s) < 1000 for s in S)
    moved = sum(first(s, "r17") != first(s, "r22") for s in S)
    seats = "".join(f'<li>{sym(first(s, "r22"))}<a href="/elections/{state}/{s["slug"]}">{bi(s["hi"], esc(s["en"]))}</a><b>{gap(s)}</b></li>' for s in close[:8])
    body = f"""<div class="svy"><section class="card assess"><h2>{bi("कौन कहां खड़ा है", "Where each side stands")}</h2><div class="who">{"".join(f'<div style="--p:{colour(x["p"])}">{sym(x["p"], "lg")}<div><h3>{party_name(x["p"])}</h3><p class="call">{bi(*x["tag"])}</p><p>{bi(*x["text"])}</p></div></div>' for x in a["parties"])}</div></section>
<div class="cols even"><section class="card"><h2>{bi("घाटी और पहाड़ का फ़र्क़", "Valley and hills")}</h2>{table}<p class="fine">{bi("2017 और 2022 में जीती सीटें, 2024 में लोकसभा वोट की बढ़त। 2024 में भाजपा ने आउटर मणिपुर की 28 विधानसभा सीटों पर अपना उम्मीदवार नहीं उतारा था, उसने NPF का साथ दिया था।", "Seats won in 2017 and 2022, and seats led in the 2024 Lok Sabha vote. In 2024 the BJP had no candidate in the 28 assembly seats of Outer Manipur, where it backed the NPF.")}</p></section>
<section class="card"><h2>{bi("इन सीटों पर नज़र", "Seats to watch")}</h2><p>{bi(f"2022 में {thin} सीटों का फ़ैसला 1,000 से कम वोटों से हुआ था। 2017 से 2022 के बीच {moved} सीटों पर जीतने वाली पार्टी बदल गई।", f"In 2022, {thin} seats were decided by fewer than 1,000 votes. Between 2017 and 2022, {moved} seats changed party.")}</p><ul class="tight">{seats}</ul><p class="fine">{bi("2022 का विजेता और जीत का अंतर, वोटों में।", "The 2022 winner and the winning margin in votes.")}</p></section></div>
<section class="card"><h2>{bi("क्या बात नतीजा बदल सकती है", "What could change the result")}</h2><ul class="plain">{"".join(f"<li>{bi(*x)}</li>" for x in a["change"])}</ul></section></div>"""
    return head, body


def beside(D, date, tot):
    """Our forecast and the survey next to each other, statewide."""
    ft, st, fs, ss = forecast_tally(D), tally(D), forecast_share(D), state_share(D)
    fc, sc = D["forecast"]["chance"], D["survey"].get("chance") or {}
    row = lambda k: f'<tr><td>{side_sym(k, "sm")}{bi(*side_name(k))}</td><td class="r"><b>{ft.get(k, 0)}</b></td><td class="r">{st.get(k, 0)}</td><td class="r"><b>{fs.get(k, 0):.1f}%</b></td><td class="r">{ss.get(k, 0):.1f}%</td><td class="r"><b>{fc.get(k, "–")}{"%" if k in fc else ""}</b></td><td class="r">{sc.get(k, "–")}{"%" if k in sc else ""}</td></tr>'
    pair = f'<th class="r">{bi("अनुमान", "Forecast")}</th><th class="r">{bi("सर्वे", "Survey")}</th>'
    moved = sum(forecast_reading(D["forecast"]["seats"][k])["lead"] != reading(v)["lead"] for k, v in D["survey"]["seats"].items())
    return (f'<section class="card svy" id="compare"><h2>{bi("हमारा अनुमान और सर्वे, साथ-साथ", "Our forecast and the survey, side by side")}</h2><div class="tw"><table class="cmp"><thead>'
            f'<tr><th></th><th colspan="2">{bi("सीटें", "Seats")}</th><th colspan="2">{bi("वोट", "Votes")}</th><th colspan="2">{bi("बहुमत की संभावना", "Chance of a majority")}</th></tr><tr><th></th>{pair * 3}</tr></thead><tbody>'
            + row("NDA") + row("PDA") + row("BSP") + f'</tbody></table></div><p class="fine">{bi(f"सर्वे {date[0]} का है और उसके आंकड़े बदले नहीं गए हैं। {moved} सीटों पर अनुमान और सर्वे में अलग-अलग पक्ष आगे हैं।", f"The survey is dated {date[1]} and its figures are unchanged. In {moved} seats the forecast and the survey have different sides ahead.")}</p></section>')


def state_share(D):
    """Vote share across the state, each seat weighted by the votes polled there in 2022."""
    t, w = {}, 0
    for s in D["seats"]["seats"]:
        q, v = s["r22"]["polled"], D["survey"]["seats"][str(s["no"])]["v"]
        w += q
        for p, x in v.items():
            k = side_of(p)
            t[k] = t.get(k, 0) + x * q
    return {k: x / w for k, x in t.items()}


def METHOD(f, hi_day, tot, own=True, state=""):
    day = dt.date.fromisoformat(f["date"])
    if not own:
        k, t = max(f["expect"], key=f["expect"].get), LINE["say"]
        st_en, st_hi = BY_KEY[state][1], HI_NAME[state]
        avg = (f"बड़े अंक इन 40,000 चुनावों में मिली सीटों का औसत हैं, जिन्हें पूरे अंकों में ऐसे लिखा गया है कि जोड़ {tot} आए। नक़्शे की गिनती इनसे अलग होती है, क्योंकि हर बढ़त जीत में नहीं बदलती।", f"The big numbers are the average seats won in those 40,000 elections, rounded so they add up to {tot}. A count of the map comes out differently, because not every lead turns into a win.")
        if "wide" in f:
            lo, up = f["wide"][k]
            avg = (avg[0] + f" तीन में से दो बार {side_name(k)[0]} की सीटें {lo} से {up} के बीच रहीं।", avg[1] + f" Two times out of three {side_name(k)[1]} won between {lo} and {up}.")
        pts = [(f"यह Newswalas का अपना अनुमान है, तारीख़ {hi_day}। {st_hi} में हमने अभी कोई सर्वे नहीं किया है।", f"This is Newswalas's own estimate, dated {day.day} {day:%B %Y}. We have not run a survey in {st_en} yet."),
               (f"पूरे राज्य का रुख़ दूसरी एजेंसियों के प्रकाशित सर्वे के औसत से आता है। {t['since'][0]} के बाद हर एजेंसी का सबसे नया सर्वे लिया गया। किसी पार्टी के लिए कराए गए सर्वे और दूसरे सर्वे के औसत छोड़ दिए गए।", f"The statewide mood is the average of published polls by other agencies: the latest from each since {t['since'][1]}. Polls run for a party and averages of other polls are left out."),
               ("नए सर्वे को ज़्यादा वज़न मिलता है: हर 60 दिन पुराना होने पर सर्वे का वज़न आधा हो जाता है। " + t["polls"][0], "Newer polls count for more: a poll's weight halves for every 60 days of age. " + t["polls"][1]),
               *([(lambda say: ("फिर हमने अपनी राय से राज्य के वोट बदले: " + say(0) + "। यह बदलाव किसी सर्वे में नहीं मिला। सर्वे का औसत और उससे निकली सीटें ऊपर तालिका के साथ दी गई हैं।", "Then we changed the statewide vote on our own judgement: " + say(1) + ". No poll found this change. The poll average, and the seats it gives, are shown with the table above."))(lambda i: ", ".join(f"{side_name(x)[i]} {v:+g}".replace("-", "−") for x, v in sorted(f["adjust"].items(), key=lambda y: -y[1])))] if f.get("adjust") else []),
               ("फिर हर सीट पर देखा कि 2022 विधानसभा और 2024 लोकसभा में वहां का वोट राज्य के औसत से कितना अलग था। " + t["carry"][0], "Then we look at how far each seat's vote stood from the state average in the 2022 assembly and 2024 Lok Sabha elections. " + t["carry"][1]),
               (f"यही एक नियम सभी {tot} सीटों पर चलता है। किसी सीट का आंकड़ा हाथ से नहीं बदला गया।", f"The same rule runs for all {tot} seats. No seat was adjusted by hand."),
               ("संभावनाएं 40,000 बार चुनाव का हिसाब चलाकर निकाली गई हैं। हमने माना है कि राज्य में किसी पक्ष का वोट लगभग 5 अंक ऊपर-नीचे हो सकता है। " + avg[0], "Chances come from running the election 40,000 times. We assume a side's statewide vote can be off by about 5 points. " + avg[1]),
               t["left"]]
        return "".join(f'<li class="svy">{bi(h, e)}</li>' for h, e in pts)
    pts = [(f"Newswalas का अनुमान हमारा अपना हिसाब है, तारीख़ {hi_day}। यह सर्वे से अलग है और सर्वे के आंकड़ों को बदलता नहीं।", f"The Newswalas prediction is our own calculation, dated {day.day} {day:%B %Y}. It is separate from the survey and does not change the survey's figures."),
           ("पहले हम देखते हैं कि 2017 और 2022 के नतीजे, 2024 लोकसभा में बढ़त, इलाक़ा और गठबंधन बदलने वाले दल (रालोद, सुभासपा) हर सीट पर क्या इशारा करते हैं। राज्य का कुल रुख़ सर्वे से आता है।", "First we work out what each seat's 2017 and 2022 results, its 2024 Lok Sabha lead, its region and the parties that changed sides (RLD, SBSP) point to. The statewide mood comes from the survey."),
           ("फिर सीट के सर्वे को उससे मिलाते हैं। सर्वे इस रुख़ से जितना दूर है, अनुमान उतना ही रुख़ की तरफ़ खिंचता है। यही एक नियम सभी सीटों पर चलता है; किसी सीट का आंकड़ा हाथ से नहीं बदला गया।", "Then we combine that with the seat's survey. The further the survey is from the pattern, the more the forecast is pulled towards it. The same rule runs for every seat; no seat was adjusted by hand."),
           ("संभावनाएं 40,000 बार चुनाव का हिसाब चलाकर निकाली गई हैं। हमने माना है कि राज्य भर में NDA और PDA का फ़र्क़ लगभग 6 अंक और एक इलाक़े में 3 अंक और ऊपर-नीचे हो सकता है।", "Chances come from running the election 40,000 times. We assume the gap between NDA and PDA can be off by about 6 points statewide and by another 3 in a region."),
           ("अनुमान में उम्मीदवार, जाति के आंकड़े, दूसरे सर्वे या ख़बरें शामिल नहीं हैं। यह ग़लत भी हो सकता है।", "Candidates, caste figures, other polls and news events are not part of the forecast. It can be wrong.")]
    return "".join(f'<li class="svy">{bi(h, e)}</li>' for h, e in pts)


def dashboard(state, D, date, stories):
    cfg, st_en, st_hi = D["cfg"], BY_KEY[state][1], HI_NAME[state]
    tot, maj = cfg["total"], cfg["total"] // 2 + 1
    url = f"{BASE}elections/{state}/"
    N = D["seats"]["names"]
    top = QUIET()
    main, own, sv = LINE["main"], D["forecast"], D["survey"]
    if sv or own:
        if own:
            t, sh, rg, ch = headline(own), forecast_share(D), own["range"], own["chance"]
        else:
            t, sh, rg, ch = tally(D), state_share(D), sv.get("range") or {}, sv.get("chance") or {}
        order = sorted(t, key=lambda k: -t[k])
        a, b = order[0], order[1]
        big = "".join(f'<div class="side" style="--p:{side_col(k)}">{side_sym(k, "lg")}<div><b>{t.get(k, 0)}</b><span>{bi(*side_name(k))}</span></div></div>' for k in main)
        rest = tot - sum(t.get(k, 0) for k in main)
        others = " · ".join(bi(f"{side_name(k)[0]} {t[k]}", f"{side_name(k)[1]} {t[k]}") for k in order if k not in main and t[k])
        rb, half = "", bool((own or {}).get("wide"))      # half: the band holds the middle half of the simulated elections
        for k in main:
            if k in rg:
                lo, hi_ = rg[k]
                rb += f'<li><span>{bi(*side_name(k))}</span><span class="rng"><i style="left:{lo / tot * 100:.1f}%;width:{(hi_ - lo) / tot * 100:.1f}%;--p:{side_col(k)}"></i><u style="left:{t[k] / tot * 100:.1f}%"></u><s style="left:{maj / tot * 100:.1f}%"></s></span><b>{lo}–{hi_}</b></li>'
        if rb:
            note = (("बिंदु हमारा अनुमान है। रंगीन पट्टी में नतीजा रहने की संभावना क़रीब दो में एक है, यानी वह इससे बाहर भी जा सकता है।", "The dot is our projection. There is about a 1 in 2 chance that the result falls inside the coloured band, so it can also fall outside.") if half else
                    ("बिंदु वे सीटें हैं जहां पार्टी आज आगे है। तीन में से दो बार नतीजा इसी दायरे में रहने की उम्मीद है।", "The dot is the number of seats where the side is ahead today. We expect the result to fall inside the band two times out of three.") if own else
                    ("बिंदु आज का अनुमान है।", "The dot is today's estimate."))
            rb = f'<h3>{bi("सीटें कितनी ऊपर-नीचे हो सकती हैं", "How far the seats could move")}</h3><ul class="ranges">{rb}</ul><p class="fine">{bi(f"खड़ी रेखा बहुमत ({maj}) है। {note[0]}", f"The line is the majority mark ({maj}). {note[1]}")}</p>'
        cb = ""
        if ch:
            cb = (f'<h3>{bi("बहुमत की संभावना", "Chance of a majority")}</h3><div class="stack tall">' + "".join(
                f'<i style="flex:{x};--p:{c}">{f"<b>{x}%</b> {nm if x > 30 else ''}" if x > 10 else ""}</i>' for x, c, nm in [(ch.get(main[0], 0), side_col(main[0]), bi(*side_name(main[0]))), (ch.get("none", 0), "#8a8398", "" if len(main) == 2 else bi("किसी को नहीं", "Nobody"))] + [(ch.get(k, 0), side_col(k), bi(*side_name(k)) if len(main) == 2 else "") for k in main[1:]])
                + f'</div><p class="fine">{bi(f"{ch.get("none", 0)}% संभावना है कि किसी को बहुमत न मिले।", f"There is a {ch.get("none", 0)}% chance that nobody gets a majority.")}</p>')
        sb = bars([(side_sym(k) if k != "OTH" else sym("OTH"), bi(*side_name(k)) if k != "OTH" else bi("अन्य", "Others"), sh[k], side_col(k) if k != "OTH" else PARTIES["OTH"][2], "") for k in sorted(sh, key=lambda k: -sh[k])], "big")
        lead_line = bi(f"{side_name(a)[0]} आगे, पर मुक़ाबला कड़ा है" if t[a] - t[b] < 60 else f"{side_name(a)[0]} आगे", f"{side_name(a)[1]} ahead, but it is close" if t[a] - t[b] < 60 else f"{side_name(a)[1]} ahead")
        dots, about = "", ""
        if own and own.get("expect"):
            hi, en = side_name(a)
            lead_line = bi(f"{hi} आगे, पर बहुमत पक्का नहीं", f"{en} ahead, but a majority is not certain") if ch.get(a, 0) < 67 else bi(f"{hi} आगे", f"{en} ahead")
            lo, up = rg[a]
            dots = f'<p class="fine">{bi(f"ये अनुमानित सीटें हैं और इनका जोड़ {tot} है। {hi} की सीटें {lo} से {up} के बीच रहने की संभावना क़रीब दो में एक है।", f"These are projected seats and they add up to {tot}. There is about a 1 in 2 chance that {en} ends between {lo} and {up}.")}</p>'
            cb = cb.replace("</div><p", f'</div>{"".join(f"<p class=fine>{x}</p>" for x in [" · ".join(bi(f"{side_name(k)[0]} {ch.get(k, 0)}%", f"{side_name(k)[1]} {ch.get(k, 0)}%") for k in main)])}<p', 1)
        if sv:
            n = sum(x["n"] for x in sv["seats"].values())
            about = (bi("यह हमारा अपना अनुमान है, जो सर्वे और पुराने नतीजों से बना है। यह सर्वे या नतीजा नहीं है। ", "This is our own estimate, built from the survey and past results. It is not a survey or a result. ") if own else "") + bi(f"सर्वे की तारीख़ {date[0]}। {num(n)} लोगों से बातचीत, सभी {tot} सीटों पर।", f"Survey dated {date[1]}: {num(n)} interviews across all {tot} seats.")
        else:
            about = bi("यह हमारा अपना अनुमान है, सर्वे या नतीजा नहीं। यहां हमने अभी सर्वे नहीं किया है। यह पुराने नतीजों और दूसरी एजेंसियों के सर्वे के औसत से बना है, इसलिए इसमें ग़लती की गुंजाइश ज़्यादा है।", "This is our own estimate, not a survey or a result. We have not run a survey here yet. It is built from past results and an average of polls by other agencies, so it could be well off.")
            if own.get("adjust"):
                about = bi("यह हमारा अपना अनुमान है, सर्वे या नतीजा नहीं। यहां हमने अभी सर्वे नहीं किया है। यह दूसरी एजेंसियों के सर्वे के औसत, उसमें हमारी अपनी राय से किए गए बदलाव और पुराने नतीजों से बना है, इसलिए इसमें ग़लती की गुंजाइश ज़्यादा है।", "This is our own estimate, not a survey or a result. We have not run a survey here yet. It is built from an average of polls by other agencies, a change to it based on our own judgement, and past results, so it could be well off.")
        top = f"""<div class="svy"><section class="card hero"><div class="arc">{f'<p class="kick">{HEADLINE()}</p>' if own else ""}<h2>{lead_line}</h2><div id="hemi"></div><div class="score">{big}</div>{f'<p class="oth">{bi("बाक़ी", "Rest")} {rest}: {others}</p>' if rest else ""}{dots}</div>
<div><h3>{bi("वोट प्रतिशत", "Vote share")}</h3>{sb}{cb}{rb}</div></section>
<p class="fine">{about} <a href="#method">{bi("तरीक़ा पढ़ें", "How we did it")}</a></p>{beside(D, date, tot) if own and sv else polls_table(D) if own else ""}</div>{QUIET()}"""
    if not (sv or own or in_silence(cfg["silence"])):
        won = {}
        for x in D["seats"]["seats"]:
            p = x["r22"]["top"][0][1]
            won[p] = won.get(p, 0) + 1
        won = sorted(won.items(), key=lambda x: -x[1])
        head, more = assessment(state, D) if D["assessment"] else ("", "")
        top = f"""<section class="card hero"><div>{f'<div class="svy">{head}</div>' if head else f'<h2>{bi("अभी सीटों का अनुमान नहीं", "No seat forecast yet")}</h2><p>{bi(*NONE[state])}</p>'}</div>
<div><h3>{bi("2022 में किसने कितनी सीटें जीतीं", "Seats won in 2022")}</h3><ul class="bars big">{"".join(f'<li>{sym(p)}<span class="nm">{party_name(p)}</span><span class="tr"><i style="width:{n / won[0][1] * 100:.1f}%;--p:{colour(p)}"></i></span><b>{n}</b></li>' for p, n in won)}</ul></div></section>{more}"""
    how = METHOD(own, sitegen.hi_date(own["date"]), tot, bool(sv), state) if own else ""
    if state == "uttar-pradesh":
        how += f"""<li class="svy">{bi(f"सर्वे Newswalas का है, तारीख़ {date[0]}। वोट प्रतिशत उन लोगों का है जिन्होंने अपनी पसंद बताई।" if date else "", f"The survey is by Newswalas, dated {date[1]}. Shares are among people who named a choice." if date else "")}</li>
<li class="svy">{bi("नतीजों को महिला-पुरुष, जाति और 2022 व 2024 के नतीजों के हिसाब से संतुलित किया गया है। राज्य का वोट प्रतिशत हर सीट पर 2022 में पड़े वोटों के हिसाब से जोड़ा गया है।", "Answers are weighted on gender, caste and the 2022 and 2024 results. The state share weights each seat by the votes polled there in 2022.")}</li>
<li class="svy">{bi("हर सीट पर क़रीब 1,000 लोगों से बात हुई, इसलिए एक सीट के आंकड़े में लगभग 3 अंक ऊपर-नीचे की गुंजाइश है।", "About 1,000 people were interviewed per seat, so a share in a single seat can be off by roughly 3 points either way.")}</li>
<li>{bi("NDA में भाजपा, अपना दल (एस), रालोद, सुभासपा और निषाद पार्टी हैं। PDA में सपा और कांग्रेस। पुराने नतीजे भी आज के गठबंधन के हिसाब से रंगे हैं; 2022 में रालोद और सुभासपा सपा के साथ लड़े थे।", "NDA is BJP, Apna Dal (S), RLD, SBSP and NISHAD Party. PDA is SP and Congress. Past results are coloured by today's alliances too; in 2022 RLD and SBSP fought alongside SP.")}</li>
"""
    if state in ABOUT:
        how += "".join(f"<li>{bi(h, e)}</li>\n" for h, e in ABOUT[state]) + f"""<li>{bi("2024 के आंकड़े लोकसभा चुनाव में हर विधानसभा क्षेत्र के वोट हैं।", "The 2024 figures are the Lok Sabha votes cast in each assembly segment.")}</li>
"""
    how += f"""<li>{bi("पिछले नतीजे चुनाव आयोग के घोषित नतीजों पर आधारित हैं। वोट प्रतिशत हमने कुल पड़े वोटों से निकाला है।", "Past results are based on results declared by the Election Commission. We worked out vote shares from total votes polled.")}</li>
"""
    if D["caste"]:
        how += f"""<li>{bi("जातियों का प्रतिशत अस्थायी है और फ़ीडबैक पर आधारित है। असली मतदाताओं की तस्वीर अलग हो सकती है।", "Caste percentages are tentative and based on feedback. The actual electorate may differ.")}</li>"""
    news = "".join(f'<li><a href="/{sitegen.story_path(x)}">{bi(esc(x["hi"]["h"]), esc(x["h"]))}</a></li>' for x in stories)
    index = "".join(f'<p><b>{bi(N["districts"][d], esc(d))}</b> ' + " ".join(f'<a href="/elections/{state}/{s["slug"]}">{bi(s["hi"], esc(s["en"]))}</a>' for s in D["seats"]["seats"] if s["d"] == d) + "</p>"
                    for d in sorted({s["d"] for s in D["seats"]["seats"]}))
    inner = f"""<div class="shead"><h1>{bi(f"{st_hi} चुनाव {cfg['year']}", f"{st_en} Election {cfg['year']}")}</h1>{sharebar(f"{st_hi} चुनाव {cfg['year']}: कौन आगे?", url)}</div>
{top}
<section class="card" id="map"><div class="mh"><h2>{bi("सीट दर सीट नक़्शा", "Seat by seat map")}</h2><div class="find"><input id="find" type="search" list="seatlist" autocomplete="off"><datalist id="seatlist"></datalist></div></div>
<div class="tabs" id="layers" role="group"></div><div class="mapw"><div id="bigmap"></div><aside id="info" aria-live="polite"></aside></div><div id="legend"></div></section>
{BOTH if sv or own else '<section class="card" id="swing"></section>'}
<section class="card readers svy" id="readers" hidden></section>
<section class="card" id="table"></section>
{f'<section class="card"><h2>{bi("चुनाव की ख़बरें", "Election news")}</h2><ul class="news">{news}</ul></section>' if news else ""}
<section class="card"><details><summary>{bi("ज़िले के हिसाब से सभी सीटें", "All seats by district")}</summary><div class="idx">{index}</div></details></section>
<section class="card" id="method"><h2>{bi("ये आंकड़े कहां से आए", "Where these numbers come from")}</h2>
<ul class="plain">{how}</ul></section>"""
    if not (sv or own) and state in NONE:
        return page(f"{st_hi} चुनाव {cfg['year']}: सीट दर सीट नक़्शा और पिछले नतीजे" if not D["assessment"] else f"{st_hi} चुनाव {cfg['year']}: कौन कहां खड़ा है, हमारा आकलन", f"{st_hi} की सभी {tot} सीटों के 2022, 2017 और 2024 लोकसभा के नतीजे और पाठकों की राय। {st_en} election {cfg['year']}: map and past results for every seat.",
                    url, inner, body_attrs(state, D), [("/elections/", bi("चुनाव", "Elections"))])
    return page(f"{st_hi} चुनाव {cfg['year']}: कौन आगे, सीट दर सीट नक़्शा", f"{st_hi} की सभी {tot} सीटों का {'सर्वे' if sv or not own else 'अनुमान'}, नक़्शा और पिछले नतीजे। {st_en} election {cfg['year']}: {'survey' if sv or not own else 'forecast'}, map and past results for every seat.",
                url, inner, body_attrs(state, D), [("/elections/", bi("चुनाव", "Elections"))])


BOTH = """<div class="cols even"><section class="card" id="swing"></section><section class="card svy" id="flow"></section></div>
<div class="cols even svy"><section class="card" id="regions"></section><section class="card" id="strength"></section></div>"""


def soon_page(state, cfg):
    en, hi = BY_KEY[state][1], HI_NAME[state]
    inner = f"""<div class="shead"><h1>{bi(f"{hi} चुनाव {cfg['year']}", f"{en} Election {cfg['year']}")}</h1></div>
<section class="card soon"><p class="n">{cfg["total"]}</p><p>{bi("विधानसभा सीटें", "assembly seats")}</p><h2>{bi("सर्वे और नक़्शा जल्द", "Survey and map coming soon")}</h2>
<p><a class="btn" href="/{state}/">{bi(f"{hi} की ख़बरें", f"{en} news")}</a> <a class="btn alt" href="/elections/uttar-pradesh/">{bi("उत्तर प्रदेश का सर्वे देखें", "See the Uttar Pradesh survey")}</a></p></section>"""
    return page(f"{hi} चुनाव {cfg['year']}", f"{hi} विधानसभा चुनाव {cfg['year']}: {cfg['total']} सीटें। {en} assembly election {cfg['year']}.", f"{BASE}elections/{state}/", inner,
                'data-silence="[]"', [("/elections/", bi("चुनाव", "Elections"))])


def hub(conf, ready):
    cards = ""
    for k, c in conf["states"].items():
        en, hi = BY_KEY[k][1], HI_NAME[k]
        D = ready.get(k)
        if D and (D["survey"] or D["forecast"]):
            lineup(k)
            t = headline(D["forecast"]) if D["forecast"] else tally(D)
            tot, main = c["total"], LINE["main"]
            rest = tot - sum(t.get(x, 0) for x in main)
            body = (f'<div class="svy"><p class="kick">{HEADLINE() if D["forecast"] else bi("सर्वे", "Survey")}</p><div class="score">' + "".join(f'<div class="side" style="--p:{side_col(x)}">{side_sym(x, "lg")}<div><b>{t.get(x, 0)}</b><span>{bi(*side_name(x))}</span></div></div>' for x in main)
                    + f'</div><div class="stack">' + "".join(f'<i style="flex:{x};--p:{y}"></i>' for x, y in [(t.get(z, 0), side_col(z)) for z in main[:-1]] + [(rest, "#8a8398"), (t.get(main[-1], 0), side_col(main[-1]))]) + '</div></div>'
                    f'<p class="go">{bi(f"सभी {tot} सीटें देखें", f"See all {tot} seats")} →</p>')
        else:
            body = f'<p class="go">{bi("जल्द", "Coming soon")}</p>' if not D else f'<p class="svy">{bi(*D["assessment"]["card"]) if D["assessment"] else bi("अनुमान नहीं: अब तक कोई सर्वे प्रकाशित नहीं", "No forecast: no poll published so far")}</p><p class="go">{bi(f"सभी {c["total"]} सीटें देखें", f"See all {c["total"]} seats")} →</p>'
        cards += f'<a class="card st{" live" if D else ""}" href="/elections/{k}/"><h2>{bi(hi, en)}</h2><p>{bi(f"{c["total"]} सीटें", f"{c["total"]} seats")}</p>{body}</a>'
    return page("चुनाव 2027: पांच राज्यों में कौन आगे", "उत्तर प्रदेश, पंजाब, उत्तराखंड, मणिपुर और गोवा के विधानसभा चुनाव: सर्वे, नक़्शे और हर सीट का हाल। Assembly elections 2027 in five states.",
                f"{BASE}elections/", f'<div class="shead"><h1>{bi("चुनाव 2027", "Elections 2027")}</h1></div><div class="hub">{cards}</div>',
                f'data-silence="{esc(json.dumps([p for c in conf["states"].values() for p in c["silence"]]))}"')


def client_data(D):
    """What the dashboard's charts need, one short row per seat."""
    rows = []
    for s in D["seats"]["seats"]:
        a, b = s["r22"]["top"], s["r17"]["top"]
        row = {"n": s["no"], "u": s["slug"], "e": s["en"], "h": s["hi"], "d": s["d"], "r": s["rg"], "q": s["r22"]["polled"], "x": s["res"],
               "a": [a[0][1], round((a[0][2] - a[1][2]) / s["r22"]["polled"] * 100, 1), a[0][0]], "b": [b[0][1], b[0][0]], "l": ls_lead(s)}
        if D["survey"]:
            r = reading(D["survey"]["seats"][str(s["no"])])
            row["s"] = [r["lead"], r["margin"], r["second"], [r["sides"][k] for k in SIDES]]
        if D["forecast"]:
            r = forecast_reading(D["forecast"]["seats"][str(s["no"])])
            row["f"] = [r["lead"], r["margin"], r["second"], [r["sides"][k] for k in SIDES]]
        c = (D["caste"] or {}).get(str(s["no"]))
        if c:
            row["c"] = c[:LINE.get("castes", 12)]
        rows.append(row)
    N = D["seats"]["names"]
    return {"parties": {k: [v[0], v[1], colour(k), side_of(k), (k in DRAWN) + (k in PICTURES)] for k, v in PARTIES.items()},
            "sides": [[k, v[0], v[1], side_col(k), v[4]] for k, v in SIDES.items()], "main": LINE["main"], "order": LINE["order"], "note": LINE["note"], "caste": LINE["caste"], "cap": LINE.get("cap", ""), "regions": N["regions"], "districts": N["districts"], "castes": N["castes"], "total": D["cfg"]["total"],
            "proj": {k: D["forecast"][k] for k in ("expect", "regions", "moves")} if LINE.get("projected") and D["forecast"] else None, "seats": rows}


def build(cfg, stories=()):
    """Writes every page and returns [(address, lastmod)] for the sitemap."""
    import hashlib
    global BASE
    BASE = cfg["base_url"]
    for f in ("e.css", "e.js"):
        VER[f] = hashlib.md5(open(os.path.join(SITE, "elections", f), "rb").read()).hexdigest()[:8]
    conf = json.load(open(os.path.join(DATA, "elections.json"), encoding="utf-8"))
    ready, urls = {}, [(f"{BASE}elections/", "")]
    for st, c in conf["states"].items():
        seats = load(st, "seats.json")
        urls.append((f"{BASE}elections/{st}/", ""))
        if not seats:
            write(f"elections/{st}/index.html", soon_page(st, c))
            continue
        lineup(st)
        survey = load(st, "survey.json")
        quiet = in_silence(c["silence"])
        D = ready[st] = {"cfg": c, "seats": seats, "survey": None if quiet else survey, "forecast": None if quiet else load(st, "forecast.json"), "polls": load(st, "polls.json"), "assessment": load(st, "assessment.json"), "caste": load(st, "caste.json"), "api": "" if quiet else conf.get("poll_api", "")}
        day = dt.date.fromisoformat(survey["date"]) if survey and not quiet else None
        date = (sitegen.hi_date(survey["date"]), f"{day.day} {day:%B %Y}") if day else ("", "")
        data = json.dumps(client_data(D), ensure_ascii=False, separators=(",", ":"))
        D["ver"] = hashlib.md5(data.encode()).hexdigest()[:8]
        write(f"elections/{st}/data.json", data)
        write(f"elections/{st}/map.json", open(os.path.join(DATA, st, "map.json"), encoding="utf-8").read())
        words = ("चुनाव", "विधानसभा 2027", "प्रत्याशी", "टिकट")
        news = [x for x in stories if x.get("st") == st and (x.get("sec") or "politics") == "politics" and x.get("hi") and any(w in x["hi"]["h"] + x["hi"].get("d", "") for w in words)][:5]
        write(f"elections/{st}/index.html", dashboard(st, D, date, news))
        L = seats["seats"]
        for i, s in enumerate(L):
            near = [x for x in L if x["d"] == s["d"] and x is not s]
            write(f"elections/{st}/{s['slug']}.html", seat_page(st, s, D, date, D["api"], L[i - 1], L[(i + 1) % len(L)], near))
            urls.append((f"{BASE}elections/{st}/{s['slug']}", ""))
    write("elections/index.html", hub(conf, ready))
    return urls


def teaser():
    """Seats led by each side in the forecast (or the survey if there is none), for the strip on the home page. None while a silence period is on."""
    conf = json.load(open(os.path.join(DATA, "elections.json"), encoding="utf-8"))
    for st, c in conf["states"].items():
        seats, survey = load(st, "seats.json"), load(st, "survey.json")
        if seats and survey and not in_silence(c["silence"]):
            lineup(st)
            f = load(st, "forecast.json")
            t = forecast_tally({"forecast": f}) if f else tally({"seats": seats, "survey": survey})
            return {"st": st, "own": bool(f), "nda": t.get("NDA", 0), "pda": t.get("PDA", 0), "total": c["total"], "silence": c["silence"]}
    return None

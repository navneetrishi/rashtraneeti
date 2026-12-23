# Writing the daily rashifal

A scheduled Claude task runs this playbook once a week. It writes the horoscope for the days ahead; the site and the
morning emails pick up each day's text by date. Do not ask questions, nobody is watching the run. If a run is missed,
nothing breaks: days without written text use the text bank in `pipeline/horoscope.py`.

1. `git fetch origin main && git checkout -B <your working branch> origin/main`, then `pip install ephem`.
2. Look at the last date in `data/horoscope.json`. Write from the day after it (or from tomorrow, if that is later)
   until there are 9 days ahead of today. Read the last three days that are there, so you do not repeat them.
3. `python3 pipeline/astro.py <date> <date> ...` prints where the Moon is each day and its house from each sign. Let the
   house set the tone of the text:
   - 1 self and mood, 3 courage, siblings, short trips, 6 clearing work, rivals, routine, 7 partner and partnership,
     10 career, 11 friends and gains: a good day;
   - 2 money, family, speech, 5 children, studies, love, ideas, 9 elders, luck, learning, travel: a mixed day;
   - 4 home, mother, rest, 8 caution, private matters, 12 expense, rest, people far away: a careful day.
4. For every date and all 12 signs write `[Hindi, English]`, 80 to 120 words each. This is the opening of a one to two page
   prediction: what the day is like and why, how the morning and evening may go, two or three things to do, one thing to
   avoid. The page adds the sections on work, money, love, family, health, studies and planets by itself
   (`pipeline/rashifal_bank.py`), so do not write those one by one; tell the story of the day instead. Hindi follows `HINDI_STYLE.md` and is written from the meaning, not translated word by word.
   - Every text is original and different from the others. Do not copy or paraphrase another site's horoscope.
   - Be kind and practical. Never predict illness, death, accidents, divorce, court results or exam results. Never tell
     anyone to invest, bet, borrow, stop a medicine or buy a gemstone or remedy. Nothing about caste, religion or politics.
   - Mention the weekday or a festival only if you are sure of the date.
5. Save it as `inbox/horoscope-<first date>.json`: `{"2026-12-28": {"aries": ["हिन्दी", "English"], ...}, ...}`.
   Run `python3 pipeline/horoscope.py check inbox/horoscope-<first date>.json` until it prints OK.
6. Commit only that file and push your branch. "Relay drafts" and "Publish news" do the rest; confirm that the dates are
   in `data/horoscope.json` on origin/main.
7. End with one line: which dates were written.

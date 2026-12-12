# Scheduled news refresh (every 6 hours)

A scheduled Claude task runs this playbook every 6 hours (5:47, 11:47, 17:47, 23:47 IST) on Navneet's Claude plan (no API key).
Each run publishes **15-20 new stories** plus a fresh "In brief" list. Follow it exactly; do not ask questions,
nobody is watching the run.

## 1. Get the latest edition
- `git fetch origin main && git checkout -B <your working branch> origin/main`
- Read the headlines (`h`) and timestamps (`ts`) in `data/stories.json`. Do not repeat a story published in the
  last 48 hours unless there is a real new development (then say what is new in the headline).
- Read `HINDI_STYLE.md` before writing any Hindi.

## 2. Find the news
- Use WebSearch (mode "extended") for news from the last few hours across India: national, states, and every
  section. Search Hindi-belt states by name in Hindi or by Chief Minister's name ("<state> news <today's date>"
  works better than English state names).
- **Check dates.** Search often returns items that are weeks or months old. Only use events from the last ~24
  hours, preferably since the previous run (6 hours ago).
- WebFetch can't reach most Indian news sites from the cloud; search result snippets from several outlets are enough.

## 3. The mix for 15-20 stories
- About a third politics (`"section": "politics"`), the rest spread over india, world, business, sports,
  entertainment, tech, health, education (see SECTIONS in `pipeline/update.py`). Skip a section only if there is
  genuinely nothing new.
- Strong focus on the Hindi belt (`config.PRIORITY_STATES`): UP, Bihar, MP, Chhattisgarh, Delhi, Himachal,
  Uttarakhand, Punjab, Rajasthan, Haryana, Jharkhand. Aim for at least 5 state stories per run, plus 1-2 from other states.
- Give each story an honest `importance` 1-5.

## 4. Write the drafts
Format: docstring of `pipeline/publish_inbox.py`. Put them in `inbox/refresh-<YYYYMMDD-HHMM>-<n>.json`
(one file per 4-5 stories is fine; a list of story objects per file).
- Original writing, 350-450 English words (**at least 330**: the runner rejects bodies under ~290 words).
  Attribute facts ("according to...", "X told reporters"). Never copy wire (PTI/ANI) or outlet text.
- 2-5 real source URLs from the search results (kept in data/ for fact-checking and corrections; not shown on the site). Do not add a
  "translated from the English original" or similar disclaimer to the Hindi or state-language text.
- `"hindi"` {headline, dek, body} on every story: simple conversational Hindi written from the meaning
  (HINDI_STYLE.md). Headlines 8-12 words.
- Non-Hindi states also need `"translation"` in the state's language (`pipeline/states.py`).
- `"section"` on every draft; for non-politics a short `"category"` label (Cricket, Markets, Films...).
- **Photo:** a story about a person must show that person. Put `{"person": "Exact Wikipedia title", "caption": "..."}`
  first in `photo.queries` (use "Name (politician)" titles when ambiguous). Known working files, use as `"file"`:
  "Rahul Gandhi in Goa - 2016.jpg", "Dr. Mohan Yadav With Shri Rajnath Singh in New Delhi.jpg".
  Other queries: specific multi-word text (full name, named building), never one word. If nothing matches, the runner
  falls back to a labelled file photo of the state.
- `inbox/briefs.json`: 8-12 entries `[region, "English sentence", "Hindi sentence"]` for items too small for a story.
- Validate every file with `python3 -c "import json,sys; json.load(open(sys.argv[1]))" <file>` before committing.

## 5. Publish
- Commit only the `inbox/` files and push to your working branch (any `claude/...` branch is fine).
  The "Relay drafts" workflow copies the new inbox files to main and starts the "Publish news" workflow, which checks
  photo licences, downloads photos, rebuilds and deploys the site. (A push straight to main also publishes.)
- Check the result with `gh api "repos/navneetrishi/rashtraneeti/actions/runs?per_page=5"`. When "Publish news" has
  finished, read `data/state.json` on origin/main (last entry of `runs`): `written` lists published stories,
  `errors` lists rejects. Re-push a rejected story, fixed, as a new inbox file.
- If deploy fails with "Fetching artifact metadata failed", wait ~3 minutes and re-run it:
  `gh api -X POST repos/navneetrishi/rashtraneeti/actions/workflows/hourly.yml/dispatches -f ref=main`.
- Bad or missing photo on a published story: push `inbox/photos.json`
  `{"story-id": {"queries": [{"q": "...", "caption": "..."}], "crop": ""}}` the same way.

## 6. Report
End with one short line: how many stories were published, any rejects, and the run's time in IST.

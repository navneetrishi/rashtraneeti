# Scheduled news refresh (six times a day)

A scheduled Claude task runs this playbook six times a day (2:47 AM, then 7:47 AM, 10:47 AM, 1:47 PM, 4:47 PM and 7:47 PM IST, so stories land around 3 AM, 8 AM, 11 AM, 2 PM, 5 PM and 8 PM) on Navneet's Claude plan (no API key).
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
  hours, preferably since the previous run (3 hours ago in the daytime, 7 hours before the 3 AM run, 5 hours before the 8 AM run).
- WebFetch can't reach most Indian news sites from the cloud; search result snippets from several outlets are enough.

## 3. The mix for 15-20 stories
- About a third politics (`"section": "politics"`), the rest spread over india, world, business, sports,
  entertainment, tech, health, education (see SECTIONS in `pipeline/update.py`). Skip a section only if there is
  genuinely nothing new.
- Strong focus on the Hindi belt (`config.PRIORITY_STATES`): UP, Bihar, MP, Chhattisgarh, Delhi, Himachal,
  Uttarakhand, Punjab, Rajasthan, Haryana, Jharkhand. Aim for at least 5 state stories per run, plus 1-2 from other states.
- **Uttar Pradesh: at least 30-40% of every run** (Navneet, 20 Dec): 5-6 of 15 stories, 6-8 of 20, with `"region": "uttar-pradesh"`.
  Search UP in Hindi and by district, city, CM Yogi Adityanath, ministers, Assembly, police and courts to find enough fresh items.
  UP stories count toward the politics third and the other sections too (UP business, crime, education, health...).
- Give each story an honest `importance` 1-5.

## 4. Write the drafts
Format: docstring of `pipeline/publish_inbox.py`. Put them in `inbox/refresh-<YYYYMMDD-HHMM>-<n>.json`
(one file per 4-5 stories is fine; a list of story objects per file).
- Original writing, 350-450 English words (**at least 330**: the runner rejects bodies under ~290 words).
  Never copy wire (PTI/ANI) or outlet text.
- **Never name a news outlet as the source in the text** (Navneet, 22 Dec): no "as per Amar Ujala", "ANI reported",
  "अमर उजाला के मुताबिक़", in any language, in headlines, deks, bodies, briefs or captions. Write it as our own story.
  Attribute to the person or body that said it ("police said", "the court held", "he told reporters", "पुलिस ने बताया").
  If a claim is unconfirmed and no one can be named, say so plainly ("reports said", "this is not confirmed"), once, not
  in every paragraph. Where accounts differ, write "one report put it at..., another at...". Don't write about the
  coverage itself ("the paper's report is dated..."). An outlet may be named only when it is the news (a raid on its office).
- 2-5 real source URLs from the search results (kept in data/ for fact-checking and corrections; not shown on the site). Do not add a
  "translated from the English original" or similar disclaimer to the Hindi or state-language text.
- `"hindi"` {headline, dek, body} on every story: simple conversational Hindi written from the meaning
  (HINDI_STYLE.md). Headlines 8-12 words.
- Non-Hindi states also need `"translation"` in the state's language (`pipeline/states.py`).
- `"section"` on every draft; for non-politics a short `"category"` label (Cricket, Markets, Films...).
- **Photo: show the event, not a stock portrait.** Navneet (12 Dec) does not want the same CM portrait or state
  landmark on story after story. Give each draft photo queries that describe *this* event, most specific first:
  1. the event, place or institution with its proper name: `{"q": "Kotdwar Bird Festival", "caption": "..."}`,
     `{"q": "Silkyara tunnel"}`, `{"q": "Kuno National Park cheetah"}`, `{"q": "Magh Mela Prayagraj"}`;
  2. the person *at* something related: `{"q": "Yogi Adityanath Gorakhpur"}`, `{"q": "Mohan Yadav cabinet meeting"}`;
  3. last, `{"person": "Exact Wikipedia title", "caption": "..."}` for a story about one person (use
     "Name (politician)" titles when ambiguous). The runner then also searches Commons for photos of that person at
     events, and uses the Wikipedia portrait only if the state's stories are not already showing it.
  Every word of a `q` query must appear in the photo's file name or description, so keep queries to 2-4 strong words
  (never one generic word). The runner adds queries from the names in the headline, scores every candidate by how many
  headline and dek words describe it, and pushes photos already used on the site down, so a fresh photo of the event
  or place wins. Captions must say what the photo really shows and end "File photo." unless it is from this event.
  If you can reach Commons from the session, `python3 pipeline/photo_search.py "query" ...` lists free photos with dates,
  descriptions and `USED xN` marks; put a good unused one in `photo.file`. (Commons often rate-limits cloud
  sessions with 429; then just give good queries.) Landmark fallback is the last resort.
  Navneet (13 Dec): the photo must show the story's own people or event, never someone else. The runner now rejects
  a photo whose description names other people (another CM, a past President) but none of the story's, prefers
  recent photos (pre-2019 ones score lower, since people change jobs), and when a headline names a person it also
  searches for that person at any event before falling back to a landmark. If you set `photo.file` yourself, check
  that the first person its description names is in the story. Crops are automatic now: the runner finds the faces
  (pipeline/focus.py) and sets `crop` so heads show in the 16:9 picture, so leave `crop` empty.
- **Photo of a leader or party: use the checked bank, never the file that worked last time.** Navneet (23 Dec): the same
  photo of Rahul Gandhi in Goa was on every Congress story, because each run reused a known file name. So:
  1. `python3 pipeline/photo_search.py --bank` lists who has checked photos (Rahul Gandhi, Yogi Adityanath, Amit Shah,
     Congress and so on); `--bank "Rahul Gandhi"` shows them, least used first. Take an unused one that suits the story.
  2. The photo must be about *this* story: the person who speaks or acts in the headline, or the place it happened.
     A story where the RJD attacks Congress needs the RJD leader, not Rahul Gandhi. A photo whose caption names another
     state's event (Goa, Raigad) does not belong on an Uttar Pradesh story when a neutral or local one exists.
     **Never use a photo that puts another politician beside the story's leader.** Navneet (24 Dec): a story on Rahul
     Gandhi and Akhilesh Yadav carried a photo of Rahul with a Haryana Congress leader. A story about two leaders shows
     those two. When no free photo has them together, the runner puts one photo of each side by side; it does this by
     itself when the headline names two leaders from the bank (leave `file` empty). For other pairs set
     `"pair": ["left file.jpg", "right file.jpg"]` with a caption that says who is left and right and that these are
     two separate file photos.
  3. Before pushing run `python3 pipeline/photo_search.py --check inbox/refresh-*.json`: it lists drafts whose photo is
     missing, already on the site, or not of the leaders in the headline. Change every one you can. Courts, assemblies and stock exchanges count too: vary
     the picture, or show the person or place in the story instead.
  4. If a draft still names a bank photo that the site already shows, the runner swaps in a less used one of the same
     person. New good photos of leaders go in `pipeline/photo_bank.json`, but only after you have looked at the picture
     (put everyone else you can name in `"with"`, and `"face": "only"`, `"left"` or `"right"` for where the leader is):
     push `photo-review/request.json` with `{"bank": {"name": ["search", ...]}}` to list candidates (with addresses in
     `picks.json`), then `{"sheets": [{"file", "url"}, ...]}` for numbered preview sheets.
- **A photo Navneet sends** goes to `inbox/uploads/<name>.jpg`, with `"photo": {"upload": "<name>.jpg", "caption": "...", "credit": "..."}`
  in the draft (or in `inbox/photos.json` for a published story). Use this only for photos he supplied, never for one found online.
- `inbox/briefs.json`: 8-12 entries `[region, "English sentence", "Hindi sentence"]` for items too small for a story.
- Run `python3 pipeline/outlets.py inbox/refresh-*.json inbox/briefs.json`: it lists every sentence that names an outlet.
  Rewrite those before pushing.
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
  `{"story-id": {"queries": [{"q": "...", "caption": "..."}], "crop": ""}}` the same way (or `"file"` + `"caption"`
  for an exact Commons file). With no `file`, the runner never puts back the photo being replaced.
- Photo check, once a day is enough: `python3 pipeline/photo_search.py --used <state>` shows each state's most used
  photos. To find replacements for photos shared by many stories, push `photo-review/request.json` `{"min_uses": 3}`
  to your branch: the "Photo review" workflow searches Commons from GitHub and commits `photo-review/picks.json`
  back to the branch. Check the picks, then apply the good ones with `inbox/photos.json`.

## 6. Report
End with one short line: how many stories were published, any rejects, and the run's time in IST.

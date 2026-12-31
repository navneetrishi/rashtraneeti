# Newswalas

Indian daily news, from politics and business to sports, entertainment, tech, health and jobs, for the whole country and every state and union territory. Hindi first, with English and each state's own language.
State stories can be read in English or in the state's own language.

## How it works

Every hour, GitHub Actions runs `pipeline/update.py`:

1. Reads fresh headlines from public feeds: PIB, AIR News, and Google News searches for national news, each section and six states in rotation (all 36 states and UTs every six hours).
2. Claude, as editor, picks the most newsworthy stories across all sections not yet covered and writes one-line briefs.
3. For each pick, Claude researches the story on the web (official releases first), writes an original 350-450 word article with linked sources, chooses a freely licensed Wikimedia Commons photo with its credit, and translates state stories into that state's language.
4. The script rebuilds `site/news.js`, commits it, and publishes `site/` to GitHub Pages.

Articles are written fresh from facts; wire text (PTI, ANI and others) is never copied. Photos are Creative Commons, public domain or GODL-India, credited on each story and on the Photo credits page.

## Settings

Edit `pipeline/config.py`:

- `MODEL`: `claude-opus-5-5` (best writing) or `claude-sonnet-5-5` (about half the cost per story).
- `MONTHLY_BUDGET_USD`: spending ceiling. Each run spends only its share of what is left this month, so updates continue all month. Spend is logged in `data/state.json`.
- `MAX_STORIES_PER_RUN`, `KEEP_ON_SITE`, word counts, and the feed list.

## Setup

1. Add the repository secret `ANTHROPIC_API_KEY` (Settings > Secrets and variables > Actions).
2. Settings > Pages > Source: GitHub Actions.
3. Actions > Hourly news update > Run workflow, for a first run on demand.

Local test without calling Claude: `pip install -r requirements.txt && python pipeline/update.py --dry-run`.

## Ads and site settings

All ad and contact settings live in `site.json`. Edit it and push; the workflow rebuilds the site in about 2 minutes. Nothing ad-related shows on the site until these are filled in.

- `contact_phone`: shown on the Contact page only.
- `contact_email`, `grievance_officer` (name, email), `postal_address`: shown on the Contact, Corrections and Privacy pages. The IT Rules 2021 require digital news publishers to name a grievance officer.
- `base_url`: change to `https://yourdomain.in/` once the custom domain is live.
- `adsense.client`: the AdSense publisher ID (`ca-pub-…`). Setting it adds the AdSense verification meta tag, puts the AdSense script in the `<head>` of every page in `site/` (old story pages included), writes `ads.txt` and shows a cookie notice.
- `adsense.slots`: ad unit IDs for four positions: `top` (home, under the lead), `list` (home and state pages, after the story grid), `article` (inside stories, after the third paragraph), `end` (after each story). Use Display units. The story pages in the category folders carry `article` and `end` too. A unit takes no space until Google fills it. Leave them empty to use AdSense Auto ads only.
- `direct_ads`: government (CBC, state DIPR) or sponsor campaigns, shown before AdSense in the same position. Each entry: `{"pos": "top", "img": "ads/campaign.jpg", "url": "https://…", "alt": "…", "from": "2026-12-15", "to": "2026-12-31", "lang": "hi"}` (`url`, dates and `lang` are optional). Put the creative under `site/ads/`.
- `ads_txt_extra`: extra lines for `ads.txt` from other ad networks.
- `google_analytics_id`: the Google Analytics 4 measurement ID (`G-…`). Every publish puts the Google tag at the top of every page in `site/`, old story pages included, and adds a Google Analytics paragraph to the Privacy page. Change it to switch properties, or empty it to remove the tag everywhere.

Every publish also writes `sitemap.xml`, `robots.txt`, static policy pages (`about`, `editorial-standards`, `corrections`, `privacy`, `terms`, `contact`, `advertise`, `photo-credits`) and a crawlable page per story, so search engines and ad reviewers can read the articles.

## Astrology and daily horoscope emails

`/astrology/` shows the day's rashifal for all 12 signs in Hindi and English, and `/astrology/<sign>` one sign. `pipeline/astro.py` works out the Moon's sign, nakshatra and tithi at sunrise in New Delhi. The texts are in `data/horoscope.json`, written ahead by a weekly Claude task that follows `HOROSCOPE.md`; a day without a written text uses the text bank in `pipeline/horoscope.py`. The longer sections on each sign's page (work, money, love, family, health, studies, planets) come from `pipeline/rashifal_bank.py`, chosen by where the Moon and planets are that day. The date-of-birth box finds a reader's Moon sign in their own browser from `site/moon-signs.js` (written once by `pipeline/moon_signs.py`, good until 2035).

Emails go out through [Brevo](https://www.brevo.com) from the "Horoscope emails" workflow at about 5:20 AM IST. Subscribers' addresses are kept only in Brevo, never in this public repository or its logs. To turn the emails on:

1. In Brevo, authenticate the domain newswalas.com (Settings > Senders, domains & dedicated IPs) and add the sender in `site.json` (`horoscope_email.sender_email`).
2. Create an API key in Brevo and save it as the repository secret `BREVO_API_KEY`.
3. Run Actions > Horoscope emails > Run workflow with "Only create the lists and fields" ticked.
4. In Brevo, create a sign-up form with the fields EMAIL, RASHI and LANG, no CAPTCHA, adding people to the list "Rashifal subscribers", with double confirmation. Send people to `https://www.newswalas.com/astrology/?sub=check` after they submit and `https://www.newswalas.com/astrology/?sub=ok` after they confirm.
5. Put the form's address (`https://….sibforms.com/serve/…`, from its "Simple HTML" code) in `site.json` as `horoscope_email.form_url`. The form then appears on the astrology pages and the privacy policy gains a paragraph about it. Leave it empty and the site shows the horoscope without a sign-up form.

Brevo's free plan sends 300 emails a day; the workflow warns when subscribers pass 240.

## Weather and panchang on the home page

- `pipeline/today.py` writes `site/today.js` at every publish: tithi, nakshatra, yoga and lunar month for the next 45 days (at sunrise in New Delhi, from the Sun and Moon positions) and hourly weather for the cities in `CITIES`. Sunrise, sunset and Rahu Kaal are worked out in the reader's browser for the chosen city.
- The panel sits below the cover story, reels, Uttar Pradesh, politics and radio (the order of the front page is in home() in site/index.html). The home page opens with news. The panel is one line until it is tapped.
- The date box in the panel shows any day from 1950 to 2050. Those days come from `site/panchang/<year>.json`, written once with `python pipeline/today.py years 1950 2050`, and only the year a reader picks is loaded. The forecast covers today and tomorrow only.
- Weather comes from MET Norway, which asks callers to say who they are: put the site's address in `weather_user_agent` in `site.json`. Left empty, the panel shows the panchang without weather. Only the publish job calls the service.

## Reels, listening and festival posters

- `/reels/` shows one story a screen, made in `site/index.html` from the same `news.js`.
- The Listen buttons play a recording of each story, in Hindi and English, made by the free Supertonic 3 voice. "Record voices" (`.github/workflows/voice.yml`) runs after every publish and records new stories, newest first; they reach the site about 10 to 30 minutes after the story. It runs on GitHub's machines, so there is no key and no cost per story. The recordings are kept in the Actions cache, never in the repository.
- **If a word is said wrongly**, add it to `SAY_HI` or `SAY_EN` in `pipeline/spoken.py`. That file also turns numbers, times, money and short forms into words. Stories that contain the word are recorded again on the next run. To change the voice, edit `SPEAKER` in `pipeline/voice.py` (0 to 4 are women, 5 to 9 men); every story on the site is then recorded again, which takes a few hours.
- `site/listen.js` plays the recordings. Stories without one (just published, in the archive, or in another Indian language) are read by the reader's own phone or computer, as before. The player shows "AI आवाज़" while a recording plays; keep that label.
- `/festivals/` and `site/festivals.js` hold the calendar of special days and the poster maker. **Every December, add the next year's dates to `MOVING`** for festivals that follow the Moon, checked against a panchang and the government holiday list. Names and photos on posters stay on the reader's phone.

## Addresses

Every address carries a category: `/uttar-pradesh/` lists a state's news and `/uttar-pradesh/<story>` is one story. A story's category is its state if it has one, otherwise its section: `national` (politics and national news), `world`, `business`, `sports`, `entertainment`, `tech`, `health` or `education`. `/politics/` lists all politics stories. The rule is `category()` in `pipeline/sitegen.py` and `catOf()` in `site/index.html`; keep the two in step.

The build writes `site/<category>/<story>.html` for each story and `site/<category>/index.html` as a copy of `site/index.html`, so edit `site/index.html` only. `site/news/` holds redirects from the addresses used before December 2026; the build also leaves a redirect behind when a story's state or section is corrected. To delete a story, remove it from `data/`, then delete its page in every category folder and in `site/news/`.

## Elections

`/elections/` lists the states going to the polls. `/elections/<state>/` is a dashboard and `/elections/<state>/<seat>` is one page per seat; all five are live. Manipur has past results and the readers' vote but no forecast, because no poll has been published there (`NONE` in `pipeline/elections.py` holds the text shown instead). Manipur's written assessment is `assessment.json`; it is our own judgement, dated, with no seat numbers. Update its text and date when the news changes. `pipeline/elections.py` builds them on every publish from `data/elections/`; the look and the charts are in `site/elections/e.css` and `e.js`. Edit the data, never the built pages.

- **New survey data**: `python pipeline/elections_import.py uttar-pradesh survey.xlsx 2026-12-15`, then commit `data/elections/uttar-pradesh/survey.json`. The workbook's layout, and how to add gender, age or other cuts, is described at the top of that file. Keep workbooks out of the repository: it is public.
- **Newswalas forecast**: `forecast.json` is our own estimate, worked out by `python pipeline/elections_forecast.py uttar-pradesh <date>` from the survey and past results (needs `numpy`; the import above runs it by itself). It is always labelled as our estimate and shown beside the survey, whose figures are never edited. One rule runs for every seat, so do not change single seats or totals by hand. The rule and its assumptions are at the top of that file and, for readers, in the method section of the dashboard.
- **A state without our own survey (Punjab, Uttarakhand, Goa)**: `polls.json` lists published statewide polls by other agencies, and `python pipeline/elections_forecast_polls.py punjab <date>` works out `forecast.json` from their average and each seat's past results. To add a poll, add it to `polls.json` and run the script again. Newer polls count for more. `adjust` in `polls.json` (Punjab) is the editor's own change to that average, in points; the page shows the poll average, the change and what the average alone would give. Remove `adjust` and run the script to go back to the polls. The top of the page shows projected seats (the average of the simulated elections, rounded to add up to all the seats), and seats with a lead of up to 3 points are marked too close to call. The pages say plainly that we have not surveyed the state. `votes.json` may name `own` (the sides every poll gives), `small` (sides that lean on assembly results only) and, per seat, `one` (the strongest other candidate's part of the others' vote, so that an independent can win). What each state's polls cover and leave out is written for readers in `SAY` in `pipeline/elections.py`; update it with the polls.
- **Another state**: add `seats.json`, `map.json`, `caste.json` (optional) and either `survey.json`, or `votes.json` with `polls.json`, in `data/elections/<state>/`, and the state's alliances, colours and vote choices to `LINEUPS` in `pipeline/elections.py`. Put the same vote choices in `CHOICES` in `poll-worker/src/index.js` and deploy it. Until `seats.json` exists the state shows a "coming soon" page.
- **Caste percentages** are tentative and based on feedback. Keep that note on every page that shows them, and publish percentages only.
- **Polling silence**: opinion polls may not be shown on electronic media in the 48 hours that end when polling closes in each phase (Section 126(1)(b), Representation of the People Act 1951). **When the Election Commission announces the schedule, add each period to `silence` in `data/elections/elections.json`.** The survey and the readers' vote then disappear by themselves in those periods. The forecast is hidden with them. Exit polls are barred separately for the whole polling period, and forecasts may be treated the same way, so check the Commission's order then and widen the periods if needed.
- **Readers' vote**: `poll-worker/` is a Cloudflare Worker (`newswalas-poll`) with a D1 database of the same name; its address is `poll_api` in `data/elections/elections.json`. To deploy a change run `wrangler deploy` there; it keeps the secret `SALT`. To set it up from nothing: create the database, run `schema.sql`, set `SALT`, deploy. While `poll_api` is empty the vote is not shown.
- Seat outlines come from DataMeet (CC BY 2.5 IN). Past results follow the declared results; vote shares are worked out from votes polled. Party symbols are drawings from open icon sets, credited at the foot of each page.

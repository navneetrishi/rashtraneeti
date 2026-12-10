# Rashtraneeti

Indian political news from Parliament to every state and union territory, updated every hour.
State stories can be read in English or in the state's own language.

## How it works

Every hour, GitHub Actions runs `pipeline/update.py`:

1. Reads fresh headlines from public feeds: PIB, AIR News, and Google News searches for national politics and for six states in rotation (all 36 states and UTs every six hours).
2. Claude, as editor, picks the most newsworthy political stories not yet covered and writes one-line briefs.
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

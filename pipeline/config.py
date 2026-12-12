"""Settings for the hourly Newswalas update. Change these, commit, and the next run uses them."""

# Claude model that researches, writes and translates the stories.
# claude-opus-5-5 gives the best writing; claude-sonnet-5-5 costs about half as much per story,
# so the same budget buys roughly twice as many stories.
MODEL = "claude-opus-5-5"
EFFORT = "medium"  # low | medium | high

# Monthly spend ceiling for the Claude API, in US dollars (about Rs 85-90 per dollar).
# Each run spends only its share of what is left this month, so the site keeps updating all month.
MONTHLY_BUDGET_USD = 100.0

# Hard caps per hourly run.
MAX_STORIES_PER_RUN = 6
MAX_BRIEFS = 12

# How many stories the site keeps on its pages (older ones stay in data/archive/).
KEEP_ON_SITE = 200  # ~2-3 days of stories at 15-20 every 6 hours

# Word count for each article.
MIN_WORDS, MAX_WORDS = 350, 450

# USD per million tokens, and per web search. Used for the budget tracker.
PRICES = {
    "claude-opus-5-5": {"in": 4.00, "out": 20.00, "cache_read": 0.20, "cache_write": 5.00},
    "claude-sonnet-5-5": {"in": 2.00, "out": 10.00, "cache_read": 0.10, "cache_write": 2.50},
    "claude-haiku-5-5": {"in": 0.10, "out": 0.50, "cache_read": 0.01, "cache_write": 0.125},
}
WEB_SEARCH_USD = 0.01

# Discovery feeds. Headlines only are read from these; stories are researched and written fresh.
def gnews(q):
    from urllib.parse import quote
    return f"https://news.google.com/rss/search?q={quote(q + ' when:1d')}&hl=en-IN&gl=IN&ceid=IN:en"

NATIONAL_FEEDS = [
    ("PIB", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3"),
    ("AIR News", "https://www.newsonair.gov.in/feed/"),
    ("Google News", gnews("India politics")),
    ("Google News", gnews("Lok Sabha OR Rajya Sabha OR Parliament India")),
    ("Google News", gnews("Election Commission of India")),
    ("Google News", gnews("BJP OR Congress party India")),
    # Other sections of the portal
    ("Google News", gnews("India news")),
    ("Google News", gnews("India world news OR foreign ministry")),
    ("Google News", gnews("Sensex OR Nifty OR RBI OR India economy")),
    ("Google News", gnews("India cricket OR hockey OR football India")),
    ("Google News", gnews("Bollywood OR Tamil cinema OR Telugu film OR Malayalam film")),
    ("Google News", gnews("ISRO OR India technology OR India science")),
    ("Google News", gnews("India health ministry OR hospital OR disease outbreak India")),
    ("Google News", gnews("exam result OR admit card OR recruitment India")),
]
STATES_PER_RUN = 6  # state feeds rotate, so all 36 are covered every six hours
# Hindi-belt states get a feed on every run (Navneet, 10 Dec 2026), on top of the rotation above.
PRIORITY_STATES = ["uttar-pradesh", "bihar", "madhya-pradesh", "chhattisgarh", "delhi", "himachal-pradesh",
                   "uttarakhand", "punjab", "rajasthan", "haryana", "jharkhand"]

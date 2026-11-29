"""Central configuration: paths, sample window, groups and thresholds."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROC = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"
RESULTS = ROOT / "results"

for _d in (DATA_PROC, FIGURES, RESULTS):
    _d.mkdir(parents=True, exist_ok=True)

# --- raw inputs -----------------------------------------------------------
RAW_PANELS = [
    DATA_RAW / "wiki_pageviews_monthly_a.csv",
    DATA_RAW / "wiki_pageviews_monthly_b.csv",
]
ARTICLES_META = DATA_RAW / "articles.csv"

# --- sample ---------------------------------------------------------------
# Wikimedia per-article pageviews begin 2015-07; we start in 2018 so that every
# series has a comparable history, and stop at the last complete month.
SAMPLE_START = "2018-01"
SAMPLE_END = "2026-10"

WIKI_PROJECT = "en.wikipedia"
WIKI_ACCESS = "all-access"
WIKI_AGENT = "user"          # excludes self-identified bots and spiders

# --- inclusion filter -----------------------------------------------------
# An article enters the main results only if it has a long enough history and
# enough traffic for monthly counts to be informative rather than Poisson noise.
MIN_MONTHS = 48
MIN_MEDIAN_VPD = 30.0        # views per day, i.e. roughly 900 views a month

# Articles that miss MIN_MONTHS but clear this are reported separately, flagged,
# rather than dropped: the Celsius article only exists from 2024 and is the
# whole point of the exercise.
MIN_MONTHS_SHORT = 20

# --- seasonal estimation --------------------------------------------------
TREND_WINDOW = 13            # months, centred rolling median
TREND_MIN_PERIODS = 7
SPIKE_LOG_THRESHOLD = 0.916  # log(2.5): deviation from the month's own seasonal
                             # median beyond which a point is a news spike

# --- factor model ---------------------------------------------------------
FACTOR_RESOLUTION = "New Year's resolution"
FACTOR_HEAT = "Air conditioning"

# --- rolling window -------------------------------------------------------
ROLL_WINDOW_MONTHS = 48
ROLL_STEP_MONTHS = 6

# Articles whose Wikipedia traffic is driven by something other than interest in
# the product: a Formula One team, a bankruptcy, a sports calendar.  The main
# results are reported with and without them.
CONFOUNDED = [
    "Red Bull", "Monster Energy", "Bang Energy", "Gatorade",
    "Yoga", "Marathon", "Running", "CrossFit", "Coca-Cola", "Pepsi",
]

# Year-block bootstrap for the group-level January spike.
BOOT_REPS = 600
BOOT_SEED = 20261128

GROUP_ORDER = [
    "fitness_energy",
    "mainstream_energy",
    "everyday_caffeine",
    "soft_drinks",
    "fitness_ritual",
    "fitness_drink",
    "sports_hydration",
    "reference",
]

GROUP_LABELS = {
    "fitness_energy": "Fitness-positioned energy",
    "mainstream_energy": "Mainstream energy drinks",
    "everyday_caffeine": "Everyday caffeine",
    "soft_drinks": "Soft drinks / sports drinks",
    "fitness_ritual": "Fitness practice (non-drink)",
    "fitness_drink": "Drinkable fitness products",
    "sports_hydration": "Sports and hydration drinks",
    "reference": "Reference series",
}

GROUP_COLORS = {
    "mainstream_energy": "#257de0",   # categorical slot 1
    "fitness_energy": "#f47230",      # slot 2
    "everyday_caffeine": "#00b894",   # slot 3
    "fitness_ritual": "#f2a600",      # slot 4
    "soft_drinks": "#ee7fac",         # slot 5
    "reference": "#008a17",           # slot 6
    "fitness_drink": "#6a4ce2",       # slot 7
    "sports_hydration": "#ec4647",    # slot 8
}

# Secondary encoding for the all-pairs charts (scatter), where colour alone
# cannot separate six categories: see references/color-formula.md.
GROUP_MARKERS = {
    "mainstream_energy": "o",
    "fitness_energy": "D",
    "everyday_caffeine": "s",
    "fitness_ritual": "^",
    "soft_drinks": "v",
    "reference": "P",
    "fitness_drink": "X",
    "sports_hydration": "*",
}

INK = "#191919"
INK_SOFT = "#666666"
GRID = "#dcdcdc"

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

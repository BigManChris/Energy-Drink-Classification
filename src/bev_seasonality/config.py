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
# Three panels, all from Google Trends, split only by when they were pulled.
RAW_PANELS = [
    DATA_RAW / "google_trends_monthly.csv",
    DATA_RAW / "google_trends_fitness_drinks.csv",
    DATA_RAW / "google_trends_entities.csv",
]
TERMS_META = DATA_RAW / "trends_terms.csv"

# --- sample ---------------------------------------------------------------
SAMPLE_START = "2018-01"
SAMPLE_END = "2026-10"
GEO = "US"

# --- inclusion ------------------------------------------------------------
# Trends rescales each series to 100 at its own maximum and rounds to integers,
# so a series that was small early on is quantised almost to nothing.  Each
# series therefore starts at the first month after which a 7-month centred
# rolling median stays above MIN_LEVEL.
MIN_LEVEL = 10.0
MIN_MONTHS = 48

# --- seasonal estimation --------------------------------------------------
TREND_WINDOW = 13            # months, centred rolling median
TREND_MIN_PERIODS = 7
SPIKE_LOG_THRESHOLD = 0.916  # log(2.5)

# --- robustness -----------------------------------------------------------
TREND_WINDOWS_TESTED = (7, 9, 13, 17, 21)
BOOT_REPS = 600
BOOT_SEED = 20261129
ROLL_WINDOW_MONTHS = 48
ROLL_STEP_MONTHS = 6

# --- the two reference series used to check the estimator -----------------
REF_RITUAL = "new year resolution"
REF_WINTER = "hot chocolate"

# Terms whose series is driven by something other than steady interest in the
# product.  Reported, but kept out of the group averages.
CONFOUNDED = ["Alani Nu", "Ghost Energy"]

GROUP_ORDER = [
    "fitness_energy",
    "mainstream_energy",
    "everyday_caffeine",
    "fitness_ritual",
    "fitness_drink",
    "sports_hydration",
    "reference",
    "entity_check",
]

GROUP_LABELS = {
    "fitness_energy": "Fitness-positioned energy",
    "mainstream_energy": "Mainstream energy drinks",
    "everyday_caffeine": "Everyday caffeine",
    "fitness_ritual": "Fitness practice (non-drink)",
    "fitness_drink": "Drinkable fitness products",
    "sports_hydration": "Sports and hydration drinks",
    "reference": "Reference series",
    "entity_check": "Entity-resolution check",
}

GROUP_COLORS = {
    "mainstream_energy": "#257de0",   # categorical slot 1
    "fitness_energy": "#f47230",      # slot 2
    "everyday_caffeine": "#00b894",   # slot 3
    "fitness_ritual": "#f2a600",      # slot 4
    "sports_hydration": "#ee7fac",    # slot 5
    "reference": "#008a17",           # slot 6
    "fitness_drink": "#6a4ce2",       # slot 7
    "entity_check": "#ec4647",        # slot 8
}

# Secondary encoding for the scatter, where colour alone cannot separate this
# many categories for a colour-blind reader.
GROUP_MARKERS = {
    "mainstream_energy": "o",
    "fitness_energy": "D",
    "everyday_caffeine": "s",
    "fitness_ritual": "^",
    "sports_hydration": "v",
    "reference": "P",
    "fitness_drink": "X",
    "entity_check": "*",
}

INK = "#191919"
INK_SOFT = "#666666"
GRID = "#dcdcdc"

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

"""Layer 3: the same estimator applied to Google Trends.

Google Trends answers the two objections that Wikipedia could not.

  * It separates the brands.  "Celsius (drink)" and "Alani Nu" both redirect to
    one Wikipedia article; Trends has a distinct topic for each.
  * It has a drink-specific topic for Red Bull, which removes the Formula One
    contamination that gave the Wikipedia series its largest January deficit.

Two corrections that Layer 1 needed must *not* be applied here:

  * no days-in-month adjustment -- a Trends value is a share of searches within
    the same month, so month length cancels in the numerator and denominator;
  * no common traffic index -- Trends is already normalised by total search
    volume, so there is no platform-wide drift to divide out.

What Trends adds instead is a scaling problem.  Each series is rescaled to 100
at its own maximum and rounded to integers, so a series that was small early in
the sample is quantised almost to nothing.  Celsius reads 0 until 2019 and
single digits until 2021.  The fix is a start rule rather than a flat filter:
a series begins at the first month from which its rolling median stays above
`MIN_LEVEL`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C

TRENDS_RAW = C.DATA_RAW / "google_trends_monthly.csv"
TRENDS_FITNESS = C.DATA_RAW / "google_trends_fitness_drinks.csv"

MIN_LEVEL = 10        # Trends points, below which integer rounding bites
MIN_MONTHS = 48

GROUPS = {
    "Celsius": "fitness_energy",
    "Alani Nu": "fitness_energy",
    "Monster Energy": "mainstream_energy",
    "Red Bull": "mainstream_energy",
    "Energy drink": "mainstream_energy",
    "coffee": "everyday_caffeine",
    "iced coffee": "everyday_caffeine",
    "starbucks": "everyday_caffeine",
    # Fitness *practice*: things you do, not things you drink.
    "Creatine": "fitness_ritual",
    "gym": "fitness_ritual",
    # Drinkable fitness products: the control group that decides whether the
    # January term belongs to gym behaviour or travels into a beverage.
    "Pre-workout": "fitness_drink",
    "protein powder": "fitness_drink",
    "protein shake": "fitness_drink",
    "whey protein": "fitness_drink",
    "bcaa": "fitness_drink",
    "Optimum Nutrition": "fitness_drink",
    "Myprotein": "fitness_drink",
    "Premier Protein": "fitness_drink",
    # Sports and hydration drinks.
    "Gatorade": "sports_hydration",
    "Powerade": "sports_hydration",
    "Liquid IV": "sports_hydration",
    "LMNT": "sports_hydration",
    "electrolyte drink": "sports_hydration",
    # Fitness-positioned energy drinks.
    "C4 Energy": "fitness_energy",
    "Ghost Energy": "fitness_energy",
    "new year resolution": "reference",
    "hot chocolate": "reference",
}

# Terms whose Trends series is known to be driven by something other than
# steady consumer interest in the product.
CONFOUNDED = ["Alani Nu", "Ghost Energy"]


def shared_peak_months(df: pd.DataFrame) -> pd.Series:
    """How many series hit their all-time maximum in each month.

    A Trends value is a share of searches, so unrelated terms should not peak
    together.  When many do, something happened to the measurement rather than
    to the world, and the month deserves a look.
    """
    peaks = df.idxmax()
    return peaks.value_counts().sort_values(ascending=False)


def load() -> pd.DataFrame:
    frames = []
    for path in (TRENDS_RAW, TRENDS_FITNESS):
        if not path.exists():
            continue
        d = pd.read_csv(path, dtype={"month": str}).set_index("month")
        d.index = pd.PeriodIndex(d.index, freq="M")
        frames.append(d)
    df = pd.concat(frames, axis=1)
    return df.loc[:, ~df.columns.duplicated()].sort_index()


def trim_start(s: pd.Series, min_level: float = MIN_LEVEL) -> pd.Series:
    """Drop the quantised early tail of a series.

    The series starts at the first month after which a 7-month centred rolling
    median never falls back below `min_level`.
    """
    roll = s.rolling(7, center=True, min_periods=4).median()
    ok = roll >= min_level
    if not ok.any():
        return s.iloc[0:0]
    # Last point where the condition fails, then everything after it.
    fails = np.where(~ok.values)[0]
    start = (fails[-1] + 1) if len(fails) else 0
    return s.iloc[start:]


def build() -> dict:
    df = load()
    meta = pd.DataFrame({"group": pd.Series(GROUPS)})
    series, dropped = {}, {}
    for col in df.columns:
        # The reference series are spiky by construction -- "new year
        # resolution" sits near 3 for eleven months and jumps to 83 in January
        # -- so a level filter would throw away exactly the series the
        # specification check needs.  They are exempt from the trim.
        if GROUPS.get(col) == "reference":
            s = df[col].astype(float)
        else:
            s = trim_start(df[col].astype(float))
        if len(s) >= MIN_MONTHS:
            series[col] = s
        else:
            dropped[col] = len(s)
    panel = pd.DataFrame(series)
    quality = pd.DataFrame({
        "group": meta["group"].reindex(df.columns),
        "n_months_raw": df.notna().sum(),
        "n_months_used": [len(series[c]) if c in series else dropped.get(c, 0)
                          for c in df.columns],
        "first_used": [str(series[c].index[0]) if c in series else ""
                       for c in df.columns],
        "median_level": df.median().round(1),
        "included": [c in series for c in df.columns],
    })
    return {"raw": df, "panel": panel, "meta": meta, "quality": quality,
            "included": list(series), "dropped": dropped}


def compare(wiki_fits: pd.DataFrame, trends_fits: pd.DataFrame) -> pd.DataFrame:
    """Group-level January spike from each source, side by side."""
    a = wiki_fits.groupby("group")["jan_spike"].mean().rename("wikipedia")
    b = trends_fits.groupby("group")["jan_spike"].mean().rename("google_trends")
    out = pd.concat([a, b], axis=1)
    out["difference"] = out["google_trends"] - out["wikipedia"]
    order = [g for g in C.GROUP_ORDER if g in out.index]
    return out.loc[order]

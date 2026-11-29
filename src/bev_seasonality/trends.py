"""Loading and preparing the Google Trends panel.

Two corrections that a pageview analysis would need are deliberately absent
here, because a Trends value is a share of searches within its own month:

  * no days-in-month adjustment — month length cancels in the numerator and
    the denominator;
  * no platform traffic index — Trends is already normalised by total search
    volume, so there is no site-wide drift to divide out.

What Trends adds instead is quantisation.  Each series is rescaled to 100 at
its own maximum and rounded to integers, so a series that was small early in
the sample is quantised almost to nothing — Celsius reads 0 until 2019 and
single digits until 2021.  The fix is a start rule rather than a flat filter:
a series begins at the first month from which its rolling median stays above
`MIN_LEVEL`.

Because each term was pulled in its own request, every series uses the full
0–100 range and **levels are not comparable across terms**.  That is fine for
seasonality, which is estimated within each series, and rules out any
statement here about relative size.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def load_meta() -> pd.DataFrame:
    return pd.read_csv(C.TERMS_META).set_index("term")


def load_raw() -> pd.DataFrame:
    frames = []
    for path in C.RAW_PANELS:
        if not path.exists():
            continue
        d = pd.read_csv(path, dtype={"month": str}).set_index("month")
        d.index = pd.PeriodIndex(d.index, freq="M")
        frames.append(d)
    df = pd.concat(frames, axis=1)
    df = df.loc[:, ~df.columns.duplicated()].sort_index()
    start, end = pd.Period(C.SAMPLE_START, freq="M"), pd.Period(C.SAMPLE_END, freq="M")
    df = df.loc[start:end].astype(float)
    # A zero means the term was below Trends' reporting floor that month,
    # not that interest was zero; it is missing, and log(0) is not.
    return df.mask(df <= 0)


def trim_start(s: pd.Series, min_level: float = C.MIN_LEVEL) -> pd.Series:
    """Drop the integer-quantised early tail of a series."""
    roll = s.rolling(7, center=True, min_periods=4).median()
    ok = roll >= min_level
    if not ok.any():
        return s.iloc[0:0]
    fails = np.where(~ok.values)[0]
    start = (fails[-1] + 1) if len(fails) else 0
    return s.iloc[start:]


def build(write: bool = True) -> dict:
    """Return the analysis panel, the metadata and a quality table."""
    raw = load_raw()
    meta = load_meta()

    series, dropped = {}, {}
    for col in raw.columns:
        role = meta["role"].get(col, "analysis")
        # The reference series are spiky by construction — "new year
        # resolution" sits near 3 for eleven months and jumps to 83 in
        # January — so a level filter would throw away exactly the series the
        # specification check needs.  Same for the entity-check terms, which
        # exist to be compared, not filtered.
        s = raw[col] if role in ("factor_check", "entity") else trim_start(raw[col])
        if len(s.dropna()) >= C.MIN_MONTHS:
            series[col] = s
        else:
            dropped[col] = len(s.dropna())

    panel = pd.DataFrame(series)
    quality = pd.DataFrame({
        "group": meta["group"].reindex(raw.columns),
        "query_type": meta["query_type"].reindex(raw.columns),
        "n_months_raw": raw.notna().sum(),
        "n_months_used": [len(series[c].dropna()) if c in series else dropped.get(c, 0)
                          for c in raw.columns],
        "first_used": [str(series[c].dropna().index[0]) if c in series else ""
                       for c in raw.columns],
        "median_level": raw.median().round(1),
        "included": [c in series for c in raw.columns],
    })

    out = {"raw": raw, "panel": panel, "meta": meta, "quality": quality,
           "included": list(series), "dropped": dropped}
    if write:
        panel.to_csv(C.DATA_PROC / "trends_panel.csv")
        quality.to_csv(C.DATA_PROC / "term_quality.csv")
    return out


def analysis_terms(d: dict) -> list[str]:
    """Included terms that belong to an analysis group."""
    meta = d["meta"]
    return [c for c in d["panel"].columns
            if meta["role"].get(c) == "analysis"]


def shared_peak_months(df: pd.DataFrame) -> pd.Series:
    """How many series reach their all-time maximum in each month.

    A Trends value is a share of searches, so unrelated terms should not peak
    together.  When many do, something happened to the measurement rather than
    to the world, and the month deserves a look.
    """
    return df.idxmax().value_counts().sort_values(ascending=False)

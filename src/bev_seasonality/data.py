"""Loading and cleaning the Google Trends data.

Google Trends gives a number from 0 to 100 for each month, where 100 is the
busiest month that term has ever had. It is a *share* of all searches, so it
already accounts for the internet getting bigger and for months having
different numbers of days. Nothing needs correcting for that.

One thing does need handling. Because every series is squashed onto a 0-100
scale and rounded to whole numbers, a term that was small years ago reads as
0, 1, 2 for a long time before it takes off. Those early numbers are too
coarse to measure anything with, so each series starts at the first month
after which it stays reliably above 10.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def load_terms() -> pd.DataFrame:
    """The list of search terms, what was queried, and which group it is in."""
    return pd.read_csv(C.TERMS_META).set_index("term")


def load_raw() -> pd.DataFrame:
    """All three Trends files, joined into one table: months x terms."""
    frames = []
    for path in C.RAW_PANELS:
        if path.exists():
            d = pd.read_csv(path, dtype={"month": str}).set_index("month")
            d.index = pd.PeriodIndex(d.index, freq="M")
            frames.append(d)
    df = pd.concat(frames, axis=1)
    df = df.loc[:, ~df.columns.duplicated()].sort_index()
    start, end = pd.Period(C.SAMPLE_START, freq="M"), pd.Period(C.SAMPLE_END, freq="M")
    df = df.loc[start:end].astype(float)
    # A zero means the term was below the reporting floor, not that nobody
    # searched for it. Treat it as missing, because log(0) is not a number.
    return df.mask(df <= 0)


def trim_quantised_start(s: pd.Series) -> pd.Series:
    """Cut off the early part of a series where the numbers are too coarse."""
    rolling = s.rolling(7, center=True, min_periods=4).median()
    good = rolling >= C.MIN_LEVEL
    if not good.any():
        return s.iloc[0:0]
    bad = np.where(~good.values)[0]
    return s.iloc[(bad[-1] + 1) if len(bad) else 0:]


def build(write: bool = True) -> dict:
    """Return the cleaned table of series, the term list and a quality report."""
    raw, terms = load_raw(), load_terms()
    kept, dropped = {}, {}
    for name in raw.columns:
        # The two reference terms are spiky on purpose, so they skip the trim.
        role = terms["role"].get(name, "analysis")
        s = raw[name] if role == "reference" else trim_quantised_start(raw[name])
        if len(s.dropna()) >= C.MIN_MONTHS:
            kept[name] = s
        else:
            dropped[name] = len(s.dropna())

    panel = pd.DataFrame(kept)
    quality = pd.DataFrame({
        "group": terms["group"].reindex(raw.columns),
        "months_available": raw.notna().sum(),
        "months_used": [len(kept[c].dropna()) if c in kept else dropped.get(c, 0)
                        for c in raw.columns],
        "starts": [str(kept[c].dropna().index[0]) if c in kept else ""
                   for c in raw.columns],
        "used": [c in kept for c in raw.columns],
    })
    if write:
        panel.to_csv(C.DATA_PROC / "clean_panel.csv")
        quality.to_csv(C.DATA_PROC / "term_quality.csv")
    return {"raw": raw, "panel": panel, "terms": terms, "quality": quality,
            "dropped": dropped}

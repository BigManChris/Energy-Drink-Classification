"""Build the analysis panel from the raw Wikimedia pageview exports.

Three things happen here, and they all matter for the results:

1.  Counts are converted to *views per day*.  February is 10% shorter than
    January, so raw monthly counts would manufacture a January "lift" of about
    10% for every series in the sample.
2.  A common traffic index is estimated and divided out.  English Wikipedia
    traffic has fallen heavily over the sample, so a within-year ratio such as
    January / previous-quarter is biased downwards by the drift.  The index is
    the cross-sectional median of each article's traffic relative to its own
    median, so it is a level-free measure of "how busy Wikipedia was".
3.  An inclusion filter drops series that are too short or too thin.
"""
from __future__ import annotations

import calendar

import numpy as np
import pandas as pd

from . import config as C


def load_raw() -> pd.DataFrame:
    """Return the merged wide panel indexed by month-end timestamp."""
    frames = []
    for path in C.RAW_PANELS:
        df = pd.read_csv(path, dtype={"month": str})
        df = df.set_index("month")
        frames.append(df)
    wide = pd.concat(frames, axis=1)
    wide.index = pd.to_datetime(wide.index, format="%Y%m").to_period("M")
    wide = wide.sort_index()
    start = pd.Period(C.SAMPLE_START, freq="M")
    end = pd.Period(C.SAMPLE_END, freq="M")
    wide = wide.loc[start:end]
    return wide


def load_meta() -> pd.DataFrame:
    meta = pd.read_csv(C.ARTICLES_META)
    return meta.set_index("article")


def to_views_per_day(wide: pd.DataFrame) -> pd.DataFrame:
    days = pd.Series(
        [calendar.monthrange(p.year, p.month)[1] for p in wide.index],
        index=wide.index,
        dtype=float,
    )
    return wide.div(days, axis=0)


def traffic_index(vpd: pd.DataFrame, included: list[str]) -> pd.Series:
    """Common traffic index: cross-sectional median of article-relative traffic.

    Each included series is divided by its own median, which removes level
    differences, and the median across articles is taken month by month.  The
    result is normalised to 1.0 over the whole sample.
    """
    sub = vpd[included]
    rel = sub.div(sub.median(axis=0), axis=1)
    idx = rel.median(axis=1)
    return idx / idx.median()


def build(write: bool = True) -> dict[str, pd.DataFrame | pd.Series]:
    wide = load_raw()
    meta = load_meta()
    wide = wide.mask(wide <= 0)      # a zero month means the article did not
                                     # exist yet; it is missing, not zero
    vpd = to_views_per_day(wide)

    n_months = vpd.notna().sum()
    med = vpd.median(axis=0)
    included = [
        a for a in vpd.columns
        if n_months[a] >= C.MIN_MONTHS and med[a] >= C.MIN_MEDIAN_VPD
    ]
    excluded = [a for a in vpd.columns if a not in included]

    idx = traffic_index(vpd, included)
    adj = vpd.div(idx, axis=0)          # market-adjusted views per day

    quality = pd.DataFrame({
        "group": meta["group"].reindex(vpd.columns),
        "role": meta["role"].reindex(vpd.columns),
        "n_months": n_months,
        "median_vpd": med.round(2),
        "first_month": [vpd[a].first_valid_index() for a in vpd.columns],
        "included": [a in included for a in vpd.columns],
    })

    out = {
        "vpd": vpd,
        "adj": adj,
        "traffic_index": idx,
        "quality": quality,
        "meta": meta,
        "included": included,
        "excluded": excluded,
    }

    if write:
        vpd.to_csv(C.DATA_PROC / "views_per_day.csv")
        adj.to_csv(C.DATA_PROC / "views_per_day_adjusted.csv")
        idx.rename("traffic_index").to_csv(C.DATA_PROC / "traffic_index.csv")
        quality.to_csv(C.DATA_PROC / "article_quality.csv")
    return out


def long_format(frame: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    long = frame.stack(dropna=True).rename("value").reset_index()
    long.columns = ["month", "article", "value"]
    long["group"] = long["article"].map(meta["group"])
    long["year"] = long["month"].apply(lambda p: p.year)
    long["m"] = long["month"].apply(lambda p: p.month)
    long["log_value"] = np.log(long["value"])
    return long

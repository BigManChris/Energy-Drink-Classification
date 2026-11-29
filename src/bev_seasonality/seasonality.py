"""Layer 2: detrending, robust monthly seasonal profiles and news-spike flags.

The estimator is deliberately median-based.  Wikipedia series contain large
one-off spikes driven by news and vandalism (for example Coca-Cola in late
2019, Pepsi in February 2026), and a mean-based seasonal estimate would absorb
them.  A recurring spike that happens every year in the same month -- yoga in
June, for International Yoga Day -- is genuine seasonality and should survive,
so the order of operations is: remove trend, take the median residual *by
calendar month*, and only then call something a spike if it deviates from its
own month's seasonal value.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def detrend(series: pd.Series) -> pd.DataFrame:
    """Return log level, rolling-median trend and residual for one article."""
    s = series.dropna()
    log = np.log(s)
    trend = log.rolling(
        C.TREND_WINDOW, center=True, min_periods=C.TREND_MIN_PERIODS
    ).median()
    resid = log - trend
    return pd.DataFrame({"log": log, "trend": trend, "resid": resid})


def seasonal_profile(resid: pd.Series) -> pd.Series:
    """Median residual by calendar month, centred to mean zero."""
    by_month = resid.groupby(resid.index.month).median()
    by_month = by_month.reindex(range(1, 13))
    return by_month - by_month.mean()


def spike_flags(resid: pd.Series, profile: pd.Series) -> pd.Series:
    """True where a point sits far from its own month's seasonal value."""
    expected = pd.Series(resid.index.month, index=resid.index).map(profile)
    return (resid - expected).abs() > C.SPIKE_LOG_THRESHOLD


def build_all(adj: pd.DataFrame, min_months: int) -> dict[str, pd.DataFrame]:
    """Run the Layer 2 decomposition for every article with enough history."""
    profiles, resids, trends, spikes, stats = {}, {}, {}, {}, {}
    for article in adj.columns:
        s = adj[article].dropna()
        if len(s) < min_months:
            continue
        dec = detrend(s)
        prof = seasonal_profile(dec["resid"])
        flg = spike_flags(dec["resid"], prof)
        # Re-estimate the profile with spikes removed, so a single news event
        # cannot tilt a month that has only a few observations.
        prof2 = seasonal_profile(dec["resid"][~flg])
        profiles[article] = prof2
        resids[article] = dec["resid"]
        trends[article] = dec["trend"]
        spikes[article] = flg
        clean = dec["resid"][~flg]
        expected = pd.Series(clean.index.month, index=clean.index).map(prof2)
        stats[article] = {
            "n_months": len(s),
            "n_spikes": int(flg.sum()),
            "amplitude": float(prof2.max() - prof2.min()),
            "jan_index": float(prof2.loc[1]),
            "jul_index": float(prof2.loc[7]),
            "peak_month": int(prof2.idxmax()),
            "trough_month": int(prof2.idxmin()),
            "resid_sd_clean": float(clean.std()),
            "seasonal_r2": float(
                1.0 - np.var(clean - expected) / np.var(clean)
            ) if np.var(clean) > 0 else np.nan,
        }
    return {
        "profiles": pd.DataFrame(profiles),            # 12 x n_articles
        "resid": pd.DataFrame(resids),
        "trend": pd.DataFrame(trends),
        "spikes": pd.DataFrame(spikes),
        "stats": pd.DataFrame(stats).T,
    }


def group_resid(resid: pd.DataFrame, meta: pd.DataFrame, group: str,
                articles: list[str] | None = None) -> pd.Series:
    """Equal-weighted mean log residual across the articles in one group."""
    cols = articles if articles is not None else [
        a for a in resid.columns if meta["group"].get(a) == group
    ]
    cols = [c for c in cols if c in resid.columns]
    if not cols:
        return pd.Series(dtype=float)
    return resid[cols].mean(axis=1)

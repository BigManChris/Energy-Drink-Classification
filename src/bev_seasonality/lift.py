"""Layer 1: the January lift, and whether it is narrowing.

lift(i, y) = views-per-day in January of year y
             -------------------------------------------------
             mean views-per-day over October-December of y - 1

It is computed on both the raw series and the traffic-index-adjusted series.
The raw version is what a naive analyst would compute; the adjusted version is
the one to read, because English Wikipedia traffic fell by roughly half over
the sample and the raw ratio inherits that drift.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def january_lift(frame: pd.DataFrame) -> pd.DataFrame:
    """Long-format table of lifts: one row per article-year."""
    rows = []
    periods = frame.index
    for article in frame.columns:
        s = frame[article]
        for p in periods:
            if p.month != 1:
                continue
            prior = [p - k for k in (1, 2, 3)]          # Dec, Nov, Oct
            if any(q not in periods for q in prior):
                continue
            base_vals = s.reindex(prior)
            if base_vals.isna().any() or pd.isna(s.loc[p]) or base_vals.mean() <= 0:
                continue
            rows.append({
                "article": article,
                "year": p.year,
                "jan": float(s.loc[p]),
                "base_q4": float(base_vals.mean()),
                "lift": float(s.loc[p] / base_vals.mean()),
            })
    out = pd.DataFrame(rows)
    if not out.empty:
        out["log_lift"] = np.log(out["lift"])
    return out


def cluster_se_mean(values: pd.Series, clusters: pd.Series) -> tuple[float, float]:
    """Mean and cluster-robust standard error of a mean, clustered by `clusters`.

    With one cluster the standard error is undefined and NaN is returned.
    """
    g = pd.DataFrame({"v": values.values, "c": clusters.values})
    n = len(g)
    mean = g["v"].mean()
    per = g.groupby("c")["v"].agg(["sum", "count"])
    n_c = len(per)
    if n_c < 2:
        return mean, np.nan
    # Sum of cluster-level score contributions for the sample mean.
    scores = per["sum"] - per["count"] * mean
    meat = float((scores ** 2).sum())
    var = meat / (n ** 2)
    var *= n_c / (n_c - 1)                     # small-cluster correction
    return mean, float(np.sqrt(var))


def group_summary(lifts: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    """Mean log lift by group, with standard errors clustered by year."""
    lifts = lifts.copy()
    lifts["group"] = lifts["article"].map(meta["group"])
    rows = []
    for group, g in lifts.groupby("group"):
        mean, se = cluster_se_mean(g["log_lift"], g["year"])
        t = mean / se if se and not np.isnan(se) else np.nan
        rows.append({
            "group": group,
            "n_obs": len(g),
            "n_articles": g["article"].nunique(),
            "n_years": g["year"].nunique(),
            "mean_log_lift": mean,
            "se_clustered": se,
            "t_stat": t,
            "mean_lift_pct": (np.exp(mean) - 1) * 100,
            "median_lift_pct": (g["lift"].median() - 1) * 100,
        })
    out = pd.DataFrame(rows).set_index("group")
    order = [g for g in C.GROUP_ORDER if g in out.index]
    return out.loc[order]


def trend_in_lift(lifts: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    """Within-article OLS of log lift on year, by group.

    log lift(i, y) = a_i + b * (y - first year) + e,
    estimated with article fixed effects (demeaning) and standard errors
    clustered by year.  `b` is the narrowing test: negative means the January
    premium is shrinking.
    """
    lifts = lifts.copy()
    lifts["group"] = lifts["article"].map(meta["group"])
    rows = []
    for group, g in lifts.groupby("group"):
        g = g.copy()
        if g["article"].nunique() < 2 or g["year"].nunique() < 3:
            rows.append({"group": group, "n_obs": len(g), "beta_per_year": np.nan,
                         "se_clustered": np.nan, "t_stat": np.nan,
                         "pct_per_year": np.nan})
            continue
        g["x"] = g["year"] - g["year"].min()
        # Article fixed effects by within-group demeaning of y and x.
        g["y_d"] = g["log_lift"] - g.groupby("article")["log_lift"].transform("mean")
        g["x_d"] = g["x"] - g.groupby("article")["x"].transform("mean")
        sxx = float((g["x_d"] ** 2).sum())
        if sxx <= 0:
            continue
        beta = float((g["x_d"] * g["y_d"]).sum() / sxx)
        g["e"] = g["y_d"] - beta * g["x_d"]
        # Cluster-robust variance, clustered by year.
        meat = 0.0
        for _, cl in g.groupby("year"):
            meat += float((cl["x_d"] * cl["e"]).sum()) ** 2
        n_c = g["year"].nunique()
        var = meat / (sxx ** 2) * (n_c / max(n_c - 1, 1))
        se = float(np.sqrt(var))
        rows.append({
            "group": group,
            "n_obs": len(g),
            "beta_per_year": beta,
            "se_clustered": se,
            "t_stat": beta / se if se > 0 else np.nan,
            "pct_per_year": (np.exp(beta) - 1) * 100,
        })
    out = pd.DataFrame(rows).set_index("group")
    order = [g for g in C.GROUP_ORDER if g in out.index]
    return out.loc[order]

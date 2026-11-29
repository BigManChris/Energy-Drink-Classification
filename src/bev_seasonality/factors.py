"""Two-factor decomposition of the seasonal profiles.

Every beverage's seasonal shape is projected onto two reference shapes:

    seasonal(i, m) = b_res(i) * R(m) + b_heat(i) * H(m) + c(i) + e(i, m)

R is the seasonal profile of the "New Year's resolution" article -- a December
/ January shape that is as close to a pure resolution calendar as a public data
series gets.  H is the profile of "Air conditioning", a summer-peaking shape
that stands in for temperature.  Both are standardised, and H is orthogonalised
against R so the two loadings can be read independently.

Estimation is by Huber M-regression rather than OLS, because a profile has only
twelve points and one odd month should not set the loading.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def _standardise(x: pd.Series) -> pd.Series:
    x = x - x.mean()
    sd = x.std(ddof=0)
    return x / sd if sd > 0 else x


def build_factors(profiles: pd.DataFrame) -> pd.DataFrame:
    """Return the 12 x 2 design matrix of standardised, orthogonal factors."""
    res = _standardise(profiles[C.FACTOR_RESOLUTION])
    heat_raw = _standardise(profiles[C.FACTOR_HEAT])
    # Gram-Schmidt: strip any resolution content out of the heat factor.
    beta = float((heat_raw * res).sum() / (res * res).sum())
    heat = _standardise(heat_raw - beta * res)
    return pd.DataFrame({"resolution": res, "heat": heat})


def huber_fit(X: np.ndarray, y: np.ndarray, k: float = 1.345,
              iters: int = 50, tol: float = 1e-9) -> np.ndarray:
    """Iteratively reweighted least squares with the Huber loss."""
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        r = y - X @ beta
        s = np.median(np.abs(r - np.median(r))) / 0.6745
        if s <= 0:
            break
        u = r / s
        w = np.where(np.abs(u) <= k, 1.0, k / np.maximum(np.abs(u), 1e-12))
        W = np.sqrt(w)[:, None]
        new = np.linalg.lstsq(X * W, y * W.ravel(), rcond=None)[0]
        if np.max(np.abs(new - beta)) < tol:
            beta = new
            break
        beta = new
    return beta


def loadings(profiles: pd.DataFrame, factors: pd.DataFrame,
             meta: pd.DataFrame) -> pd.DataFrame:
    """Per-article resolution and heat loadings, in log points."""
    F = factors.reindex(range(1, 13))
    X = np.column_stack([np.ones(12), F["resolution"].values, F["heat"].values])
    rows = []
    for article in profiles.columns:
        y = profiles[article].reindex(range(1, 13)).values.astype(float)
        if np.isnan(y).any():
            continue
        b = huber_fit(X, y)
        fit = X @ b
        ss_res = float(np.sum((y - fit) ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        rows.append({
            "article": article,
            "group": meta["group"].get(article),
            "b_resolution": b[1],
            "b_heat": b[2],
            "r2": 1 - ss_res / ss_tot if ss_tot > 0 else np.nan,
            "amplitude": float(np.max(y) - np.min(y)),
            "resolution_share": (
                abs(b[1]) / (abs(b[1]) + abs(b[2]))
                if (abs(b[1]) + abs(b[2])) > 0 else np.nan
            ),
        })
    out = pd.DataFrame(rows).set_index("article")
    return out


def group_loadings(load: pd.DataFrame) -> pd.DataFrame:
    g = load.groupby("group")[["b_resolution", "b_heat", "amplitude",
                               "resolution_share"]].mean()
    g["n_articles"] = load.groupby("group").size()
    order = [x for x in C.GROUP_ORDER if x in g.index]
    return g.loc[order]


def rolling_loadings(resid: pd.DataFrame, meta: pd.DataFrame,
                     groups: list[str], factors: pd.DataFrame) -> pd.DataFrame:
    """Resolution loading of each group's aggregate series, window by window.

    The seasonal profile is re-estimated inside every window, so this asks
    whether a group's January shape is fading over time.  Factors are held
    fixed at their full-sample values so that windows are comparable.
    """
    from .seasonality import seasonal_profile, group_resid

    F = factors.reindex(range(1, 13))
    X = np.column_stack([np.ones(12), F["resolution"].values, F["heat"].values])
    periods = resid.index
    rows = []
    start_positions = range(0, len(periods) - C.ROLL_WINDOW_MONTHS + 1,
                            C.ROLL_STEP_MONTHS)
    for i0 in start_positions:
        win = periods[i0:i0 + C.ROLL_WINDOW_MONTHS]
        for group in groups:
            gr = group_resid(resid.loc[win], meta, group)
            if gr.empty or gr.notna().sum() < C.ROLL_WINDOW_MONTHS * 0.8:
                continue
            prof = seasonal_profile(gr.dropna()).reindex(range(1, 13))
            if prof.isna().any():
                continue
            b = huber_fit(X, prof.values.astype(float))
            rows.append({
                "window_start": str(win[0]),
                "window_end": str(win[-1]),
                "mid": win[len(win) // 2].to_timestamp(),
                "group": group,
                "b_resolution": b[1],
                "b_heat": b[2],
                "jan_index": float(prof.loc[1]),
            })
    return pd.DataFrame(rows)

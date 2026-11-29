"""Separating a smooth annual cycle from a January-specific spike.

Two different mechanisms can put a hump in a beverage's calendar:

  * the weather, which is smooth -- it slides in and out over months, and shows
    up as a low-order Fourier component of the seasonal profile;
  * a dated ritual, which is not smooth -- New Year resolutions arrive on
    1 January and are gone by February.

The first version of this analysis projected each profile onto the seasonal
shape of the "New Year's resolution" article.  That turned out to be a bad
factor: resolutions peak in December and January, which is also the depth of
winter, so hot chocolate loaded on the "resolution" factor as heavily as the
gym articles did.  The factor was measuring winter.

This module separates the two by construction.  For each article,

    seasonal(m) = c
                + a1 cos(2 pi m / 12) + b1 sin(2 pi m / 12)
                + a2 cos(4 pi m / 12) + b2 sin(4 pi m / 12)
                + g * 1[m = January] + e(m)

The first and second harmonics absorb anything smooth, so `g` is the part of
January that the smooth annual cycle cannot explain -- the ritual component.
The harmonic pair also yields an amplitude and a phase, i.e. how seasonal the
series is and which month it peaks in, which is the thermal reading.

Sanity check built into the results: hot chocolate should have a large annual
amplitude peaking in winter and a `g` near zero, while the New Year's
resolution article should have a large `g`.  If that ordering does not hold,
the decomposition is broken.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C


def huber_fit(X: np.ndarray, y: np.ndarray, k: float = 1.345,
              iters: int = 50, tol: float = 1e-9) -> np.ndarray:
    """Iteratively reweighted least squares with the Huber loss.

    A seasonal profile has only twelve points, so one odd month should not set
    the fit.
    """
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
            return new
        beta = new
    return beta


MONTHS = np.arange(1, 13)


def design(include_jan: bool = True) -> tuple[np.ndarray, list[str]]:
    w = 2 * np.pi * MONTHS / 12.0
    cols = [np.ones(12), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)]
    names = ["const", "cos1", "sin1", "cos2", "sin2"]
    if include_jan:
        cols.append((MONTHS == 1).astype(float))
        names.append("jan")
    return np.column_stack(cols), names


def fit_profile(profile: pd.Series) -> dict:
    """Decompose one 12-point seasonal profile."""
    y = profile.reindex(MONTHS).values.astype(float)
    if np.isnan(y).any():
        return {}
    X, names = design(include_jan=True)
    b = huber_fit(X, y)
    coef = dict(zip(names, b))
    a1, b1, a2, b2 = coef["cos1"], coef["sin1"], coef["cos2"], coef["sin2"]

    annual_amp = float(np.hypot(a1, b1))
    # Phase of the first harmonic, converted to the month of its peak.
    phase = np.arctan2(b1, a1)
    peak = float(((phase / (2 * np.pi)) * 12.0) % 12.0)
    peak_month = peak if peak > 0 else 12.0

    fit = X @ b
    ss_res = float(np.sum((y - fit) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))

    # How much of the variance the smooth part alone explains, so the marginal
    # contribution of the January term is visible.
    Xs, _ = design(include_jan=False)
    bs = huber_fit(Xs, y)
    ss_res_s = float(np.sum((y - Xs @ bs) ** 2))

    return {
        "jan_spike": float(coef["jan"]),
        "annual_amp": annual_amp,
        "annual_peak_month": peak_month,
        "semiannual_amp": float(np.hypot(a2, b2)),
        "r2_full": 1 - ss_res / ss_tot if ss_tot > 0 else np.nan,
        "r2_smooth_only": 1 - ss_res_s / ss_tot if ss_tot > 0 else np.nan,
        "jan_share_of_r2": (
            (ss_res_s - ss_res) / ss_tot if ss_tot > 0 else np.nan
        ),
    }


def fit_all(profiles: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for article in profiles.columns:
        d = fit_profile(profiles[article])
        if d:
            d["group"] = meta["group"].get(article)
            rows[article] = d
    out = pd.DataFrame(rows).T
    num = [c for c in out.columns if c != "group"]
    out[num] = out[num].astype(float)
    out["peak_month_name"] = [
        C.MONTH_NAMES[int(round(m)) % 12] for m in out["annual_peak_month"]
    ]
    # Signed thermal score: the annual cycle projected onto a July peak, so
    # positive means a summer-peaking series and negative a winter-peaking one.
    out["summer_score"] = out["annual_amp"] * np.cos(
        2 * np.pi * (out["annual_peak_month"] - 7.0) / 12.0
    )
    return out


def group_summary(fits: pd.DataFrame) -> pd.DataFrame:
    g = fits.groupby("group")[["jan_spike", "annual_amp", "summer_score",
                               "semiannual_amp", "r2_full",
                               "jan_share_of_r2"]].mean()
    # Circular mean of the peak phase: a plain average of month numbers would
    # put December and January either side of midsummer.
    ang = fits.groupby("group")["annual_peak_month"].apply(
        lambda s: np.angle(np.mean(np.exp(1j * 2 * np.pi * s.values / 12.0)))
    )
    peak = (ang / (2 * np.pi) * 12.0) % 12.0
    g["annual_peak_month"] = peak.replace(0.0, 12.0)
    g["peak_month_name"] = [C.MONTH_NAMES[int(round(m)) % 12] for m in g["annual_peak_month"]]
    g["n_articles"] = fits.groupby("group").size()
    order = [x for x in C.GROUP_ORDER if x in g.index]
    return g.loc[order]


def rolling_jan_spike(resid: pd.DataFrame, meta: pd.DataFrame,
                      groups: list[str]) -> pd.DataFrame:
    """Re-estimate the January spike of each group inside rolling windows."""
    from .seasonality import group_resid, seasonal_profile

    periods = resid.index
    rows = []
    for i0 in range(0, len(periods) - C.ROLL_WINDOW_MONTHS + 1, C.ROLL_STEP_MONTHS):
        win = periods[i0:i0 + C.ROLL_WINDOW_MONTHS]
        for group in groups:
            gr = group_resid(resid.loc[win], meta, group)
            if gr.empty or gr.notna().sum() < C.ROLL_WINDOW_MONTHS * 0.8:
                continue
            prof = seasonal_profile(gr.dropna())
            d = fit_profile(prof)
            if not d:
                continue
            rows.append({
                "window_start": str(win[0]), "window_end": str(win[-1]),
                "mid": win[len(win) // 2].to_timestamp(), "group": group,
                "jan_spike": d["jan_spike"], "annual_amp": d["annual_amp"],
                "annual_peak_month": d["annual_peak_month"],
            })
    return pd.DataFrame(rows)


def bootstrap_group_jan(resid: pd.DataFrame, meta: pd.DataFrame,
                        groups: list[str], reps: int | None = None,
                        seed: int | None = None) -> pd.DataFrame:
    """Year-block bootstrap of each group's January spike.

    Calendar years are resampled with replacement, the group's seasonal profile
    is re-estimated on the resampled years, and the January term is refitted.
    Resampling whole years keeps each January with its own surrounding months
    and respects the fact that one unusual January moves every article at once.
    """
    from .seasonality import group_resid, seasonal_profile

    reps = reps if reps is not None else C.BOOT_REPS
    rng = np.random.default_rng(seed if seed is not None else C.BOOT_SEED)
    rows = []
    for group in groups:
        gr = group_resid(resid, meta, group).dropna()
        if gr.empty:
            continue
        years = np.array(sorted({p.year for p in gr.index}))
        point = fit_profile(seasonal_profile(gr)).get("jan_spike", np.nan)
        draws = []
        for _ in range(reps):
            pick = rng.choice(years, size=len(years), replace=True)
            parts = [gr[gr.index.year == y] for y in pick]
            samp = pd.concat(parts)
            prof = samp.groupby(samp.index.month).median().reindex(MONTHS)
            if prof.isna().any():
                continue
            prof = prof - prof.mean()
            d = fit_profile(prof)
            if d:
                draws.append(d["jan_spike"])
        draws = np.array(draws, dtype=float)
        if draws.size == 0:
            continue
        rows.append({
            "group": group,
            "jan_spike": point,
            "boot_mean": float(draws.mean()),
            "boot_se": float(draws.std(ddof=1)),
            "ci_lo": float(np.percentile(draws, 2.5)),
            "ci_hi": float(np.percentile(draws, 97.5)),
            "p_gt_zero": float((draws > 0).mean()),
            "n_draws": int(draws.size),
        })
    out = pd.DataFrame(rows).set_index("group")
    order = [g for g in C.GROUP_ORDER if g in out.index]
    return out.loc[order]

"""The model: splitting a drink's year into weather and a New Year bump.

The whole analysis is four steps, and each one is simple on its own.

STEP 1 — take out the trend.
    A brand can be growing or shrinking over the years, and that has nothing
    to do with which months are busy. So we take the logarithm of the series
    (which turns "grew 20%" into a fixed distance, whatever the level) and
    subtract a 13-month rolling median — roughly "what this term looked like
    around that time". What is left is each month's distance above or below
    its own neighbourhood.

STEP 2 — find the typical January, the typical February, and so on.
    Group those leftovers by calendar month and take the MEDIAN of each.
    The median rather than the mean, because one freak month (a news story,
    a viral post) would drag a mean around and the median ignores it. Any
    month still sitting far from its own typical value is flagged as a one-off
    and the twelve numbers are recalculated without it.

    Those twelve numbers are the term's "seasonal shape".

STEP 3 — split the shape into a smooth part and a January part.
    Weather is smooth: it slides in and out over months, so a curve that rises
    and falls once a year describes it well. A New Year resolution is not
    smooth: it arrives on 1 January and is gone by February.

    So we fit the twelve numbers with two things at once:
      * sine and cosine waves, which can draw any smooth yearly cycle
        (one wave that peaks once a year, plus one that peaks twice);
      * a switch that is ON only in January.

    Whatever January does that the waves cannot explain lands on the switch.
    That number is the "New Year bump". The size of the first wave tells you
    how seasonal the term is overall, and its timing tells you which month it
    peaks in.

    The fit uses Huber regression rather than ordinary least squares. It is
    the same idea as a line of best fit, except that one odd month gets
    quietly down-weighted instead of pulling the whole answer towards it —
    which matters a lot when you only have twelve points.

STEP 4 — ask how sure we are.
    Re-run the whole thing 600 times, each time using a random selection of
    the calendar years (some twice, some not at all), and see how much the
    answer moves. Whole years rather than single months, so each January
    keeps the months around it. The spread of those 600 answers is the
    confidence interval.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C

MONTHS = np.arange(1, 13)


# --------------------------------------------------------------- steps 1-2
def seasonal_shape(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Return (the twelve-number seasonal shape, the detrended leftovers)."""
    s = series.dropna()
    logged = np.log(s)
    trend = logged.rolling(C.TREND_WINDOW, center=True,
                           min_periods=C.TREND_MIN_PERIODS).median()
    leftover = logged - trend

    def by_month(x):
        m = x.groupby(x.index.month).median().reindex(MONTHS)
        return m - m.mean()

    shape = by_month(leftover)
    # Flag any month sitting far from its own typical value, then redo it.
    expected = pd.Series(leftover.index.month, index=leftover.index).map(shape)
    one_offs = (leftover - expected).abs() > C.SPIKE_THRESHOLD
    return by_month(leftover[~one_offs]), leftover


# ----------------------------------------------------------------- step 3
def _huber(X: np.ndarray, y: np.ndarray, k: float = 1.345) -> np.ndarray:
    """Line of best fit that is not dragged around by one odd point."""
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(50):
        resid = y - X @ beta
        scale = np.median(np.abs(resid - np.median(resid))) / 0.6745
        if scale <= 0:
            break
        u = resid / scale
        w = np.sqrt(np.where(np.abs(u) <= k, 1.0, k / np.maximum(np.abs(u), 1e-12)))
        new = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)[0]
        if np.max(np.abs(new - beta)) < 1e-9:
            return new
        beta = new
    return beta


def _design() -> np.ndarray:
    """Intercept, two pairs of waves, and a January switch."""
    w = 2 * np.pi * MONTHS / 12.0
    return np.column_stack([np.ones(12), np.cos(w), np.sin(w),
                            np.cos(2 * w), np.sin(2 * w),
                            (MONTHS == 1).astype(float)])


def split_shape(shape: pd.Series) -> dict:
    """Split a seasonal shape into weather and a New Year bump."""
    y = shape.reindex(MONTHS).values.astype(float)
    if np.isnan(y).any():
        return {}
    X = _design()
    b = _huber(X, y)
    cos1, sin1 = b[1], b[2]

    how_seasonal = float(np.hypot(cos1, sin1))
    peak = float(((np.arctan2(sin1, cos1) / (2 * np.pi)) * 12.0) % 12.0) or 12.0
    fitted = X @ b
    ss_tot = float(np.sum((y - y.mean()) ** 2))

    return {
        "new_year_bump": float(b[5]),
        "how_seasonal": how_seasonal,
        "peak_month": peak,
        "peak_month_name": C.MONTH_NAMES[int(round(peak)) % 12],
        # Positive means the term peaks in summer, negative in winter.
        "summer_or_winter": how_seasonal * float(
            np.cos(2 * np.pi * (peak - 7.0) / 12.0)),
        "fit_quality": 1 - float(np.sum((y - fitted) ** 2)) / ss_tot
        if ss_tot > 0 else np.nan,
    }


def fit_all(panel: pd.DataFrame, terms: pd.DataFrame) -> tuple[pd.DataFrame,
                                                               pd.DataFrame,
                                                               pd.DataFrame]:
    """Run the model on every term. Returns (results, shapes, leftovers)."""
    results, shapes, leftovers = {}, {}, {}
    for name in panel.columns:
        shape, leftover = seasonal_shape(panel[name])
        split = split_shape(shape)
        if not split:
            continue
        split["group"] = terms["group"].get(name)
        results[name] = split
        shapes[name] = shape
        leftovers[name] = leftover
    out = pd.DataFrame(results).T
    numeric = [c for c in out.columns if c not in ("group", "peak_month_name")]
    out[numeric] = out[numeric].astype(float)
    return out, pd.DataFrame(shapes), pd.DataFrame(leftovers)


def by_group(results: pd.DataFrame) -> pd.DataFrame:
    """Average the per-term answers within each group."""
    g = results.groupby("group")[["new_year_bump", "how_seasonal",
                                  "summer_or_winter", "fit_quality"]].mean()
    # Peak month is a direction on a circle, so average it as one: a plain
    # mean would put December and January either side of midsummer.
    angle = results.groupby("group")["peak_month"].apply(
        lambda s: np.angle(np.mean(np.exp(1j * 2 * np.pi * s.values / 12.0))))
    g["peak_month_name"] = [C.MONTH_NAMES[int(round(((a / (2 * np.pi)) * 12) % 12)) % 12]
                            for a in angle]
    g["n_terms"] = results.groupby("group").size()
    order = [x for x in C.GROUP_ORDER if x in g.index]
    return g.loc[order]


# ----------------------------------------------------------------- step 4
def confidence(leftovers: pd.DataFrame, terms: pd.DataFrame,
               groups: list[str]) -> pd.DataFrame:
    """How much does each group's New Year bump move if we reshuffle years?"""
    rng = np.random.default_rng(C.BOOT_SEED)
    rows = []
    for group in groups:
        cols = [c for c in leftovers.columns if terms["group"].get(c) == group]
        if not cols:
            continue
        pooled = leftovers[cols].mean(axis=1).dropna()
        years = np.array(sorted({p.year for p in pooled.index}))

        def bump_of(x):
            m = x.groupby(x.index.month).median().reindex(MONTHS)
            return np.nan if m.isna().any() else split_shape(m - m.mean())["new_year_bump"]

        point = bump_of(pooled)
        draws = []
        for _ in range(C.BOOT_REPS):
            pick = rng.choice(years, size=len(years), replace=True)
            sample = pd.concat([pooled[pooled.index.year == y] for y in pick])
            b = bump_of(sample)
            if not np.isnan(b):
                draws.append(b)
        draws = np.array(draws)
        rows.append({"group": group, "new_year_bump": point,
                     "low_end": float(np.percentile(draws, 2.5)),
                     "high_end": float(np.percentile(draws, 97.5)),
                     "chance_positive": float((draws > 0).mean())})
    out = pd.DataFrame(rows).set_index("group")
    return out.loc[[g for g in C.GROUP_ORDER if g in out.index]]


# ----------------------------------------------- an answer when step 3 fails
# For a brand that grew several-fold inside the sample, the January switch is
# one number estimated from six Januaries and it will not hold still. But the
# seasonal shape is twelve numbers, not one, and matching whole shapes is a
# much easier question than pinning down a single coefficient.
#
# So: compare a brand's twelve-month shape against the average shape of each
# group, using ordinary correlation, and see which it looks like. A brand is
# left out of its own group's average, so nothing is compared with itself.

MATCH_GROUPS = ["fitness_drink", "fitness_ritual", "mainstream_energy",
                "everyday_caffeine", "sports_hydration"]


def _group_shape(shapes: pd.DataFrame, terms: pd.DataFrame, group: str,
                 exclude: str | None = None) -> pd.Series:
    cols = [c for c in shapes.columns
            if terms["group"].get(c) == group and c != exclude]
    return shapes[cols].mean(axis=1)


def match_shapes(shapes: pd.DataFrame, terms: pd.DataFrame,
                 brands: list[str]) -> pd.DataFrame:
    """How much does each brand's year look like each group's year?"""
    rows = {}
    for b in brands:
        if b not in shapes:
            continue
        row = {g: float(np.corrcoef(shapes[b],
                                    _group_shape(shapes, terms, g, exclude=b))[0, 1])
               for g in MATCH_GROUPS}
        row["best_match"] = max(MATCH_GROUPS, key=row.get)
        rows[b] = row
    return pd.DataFrame(rows).T


def match_stability(leftovers: pd.DataFrame, shapes: pd.DataFrame,
                    terms: pd.DataFrame, brands: list[str],
                    reps: int = 400) -> pd.DataFrame:
    """Re-draw the years and see how often the same group still wins.

    With five groups, 20% is what you would get by guessing.
    """
    rng = np.random.default_rng(C.BOOT_SEED)
    rows = {}
    for b in brands:
        if b not in leftovers:
            continue
        lv = leftovers[b].dropna()
        years = np.array(sorted({p.year for p in lv.index}))
        wins, n = {g: 0 for g in MATCH_GROUPS}, 0
        for _ in range(reps):
            pick = rng.choice(years, size=len(years), replace=True)
            sample = pd.concat([lv[lv.index.year == y] for y in pick])
            m = sample.groupby(sample.index.month).median().reindex(MONTHS)
            if m.isna().any():
                continue
            m = m - m.mean()
            cors = {g: np.corrcoef(m, _group_shape(shapes, terms, g, exclude=b))[0, 1]
                    for g in MATCH_GROUPS}
            wins[max(cors, key=cors.get)] += 1
            n += 1
        rows[b] = {g: wins[g] / n for g in MATCH_GROUPS} if n else {}
    return pd.DataFrame(rows).T

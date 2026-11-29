"""The model: give each drink a shape, then see which shapes match.

Three steps, each simple on its own.

STEP 1 — take the growth out.
    A brand can be growing or shrinking over the years, and that has nothing
    to do with which months are busy. So take the logarithm of the series
    (which turns "grew 20%" into a fixed distance, whatever the level) and
    subtract a 13-month rolling median — roughly "what this term looked like
    around that time". What is left is each month's distance above or below
    its own neighbourhood.

STEP 2 — find the typical January, the typical February, and so on.
    Group those leftovers by calendar month and take the MEDIAN of each. The
    median rather than the mean, because one freak month — a news story, a
    viral post — would drag a mean around and the median ignores it. Any month
    still sitting far from its own typical value is flagged as a one-off and
    the twelve numbers are recalculated without it.

    Those twelve numbers are the drink's SHAPE.

STEP 3 — see which shapes match.
    Correlate a drink's twelve numbers against the average twelve numbers of
    each group. The group it correlates with most is the group it looks like.
    A term is always left out of its own group's average, so nothing is ever
    compared with itself.

    Two checks on whether a match is real:
      * redraw the calendar years at random and see how often the same group
        still wins — with five groups, guessing wins 20% of the time;
      * change how much smoothing step 1 uses and see whether the answer
        survives that too.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C

MONTHS = np.arange(1, 13)

# The groups a drink can be matched to.
MATCH_GROUPS = ["fitness_drink", "fitness_ritual", "mainstream_energy",
                "everyday_caffeine", "sports_hydration"]


# ------------------------------------------------------------- steps 1 & 2
def shape_of(series: pd.Series, window: int | None = None
             ) -> tuple[pd.Series, pd.Series]:
    """Return (the twelve-number shape, the detrended leftovers)."""
    window = window or C.TREND_WINDOW
    s = series.dropna()
    logged = np.log(s)
    trend = logged.rolling(window, center=True,
                           min_periods=max(4, window // 2)).median()
    leftover = logged - trend

    def by_month(x):
        m = x.groupby(x.index.month).median().reindex(MONTHS)
        return m - m.mean()

    shape = by_month(leftover)
    expected = pd.Series(leftover.index.month, index=leftover.index).map(shape)
    one_offs = (leftover - expected).abs() > C.SPIKE_THRESHOLD
    return by_month(leftover[~one_offs]), leftover


def all_shapes(panel: pd.DataFrame, window: int | None = None
               ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Shapes and leftovers for every term."""
    shapes, leftovers = {}, {}
    for name in panel.columns:
        shape, leftover = shape_of(panel[name], window)
        if shape.isna().any():
            continue
        shapes[name] = shape
        leftovers[name] = leftover
    return pd.DataFrame(shapes), pd.DataFrame(leftovers)


def describe(shapes: pd.DataFrame, terms: pd.DataFrame) -> pd.DataFrame:
    """A plain description of each shape: how big it is and when it peaks."""
    rows = {}
    for name in shapes.columns:
        s = shapes[name]
        rows[name] = {
            "group": terms["group"].get(name),
            "size": float(s.max() - s.min()),      # busiest minus quietest
            "busiest": C.MONTH_NAMES[int(s.idxmax()) - 1],
            "quietest": C.MONTH_NAMES[int(s.idxmin()) - 1],
            "january": float(s.loc[1]),
        }
    out = pd.DataFrame(rows).T
    for c in ("size", "january"):
        out[c] = out[c].astype(float)
    return out


# ------------------------------------------------------------------ step 3
def _group_shape(shapes: pd.DataFrame, terms: pd.DataFrame, group: str,
                 exclude: str | None = None) -> pd.Series:
    cols = [c for c in shapes.columns
            if terms["group"].get(c) == group and c != exclude]
    return shapes[cols].mean(axis=1)


def match(shapes: pd.DataFrame, terms: pd.DataFrame,
          names: list[str] | None = None) -> pd.DataFrame:
    """How much does each term's year look like each group's year?"""
    names = names if names is not None else list(shapes.columns)
    rows = {}
    for n in names:
        if n not in shapes:
            continue
        row = {g: float(np.corrcoef(shapes[n],
                                    _group_shape(shapes, terms, g, exclude=n))[0, 1])
               for g in MATCH_GROUPS}
        row["best_match"] = max(MATCH_GROUPS, key=row.get)
        rows[n] = row
    return pd.DataFrame(rows).T


def match_across_years(leftovers: pd.DataFrame, shapes: pd.DataFrame,
                       terms: pd.DataFrame, names: list[str],
                       reps: int | None = None) -> pd.DataFrame:
    """Redraw the calendar years; how often does the same group still win?"""
    reps = reps or C.BOOT_REPS
    rows = {}
    for n in names:
        if n not in leftovers:
            continue
        # One generator per term, seeded the same way every time, so a term's
        # answer never depends on which other terms were asked for alongside it.
        rng = np.random.default_rng(C.BOOT_SEED)
        lv = leftovers[n].dropna()
        years = np.array(sorted({p.year for p in lv.index}))
        wins, total = {g: 0 for g in MATCH_GROUPS}, 0
        for _ in range(reps):
            pick = rng.choice(years, size=len(years), replace=True)
            sample = pd.concat([lv[lv.index.year == y] for y in pick])
            m = sample.groupby(sample.index.month).median().reindex(MONTHS)
            if m.isna().any():
                continue
            m = m - m.mean()
            cors = {g: np.corrcoef(m, _group_shape(shapes, terms, g, exclude=n))[0, 1]
                    for g in MATCH_GROUPS}
            wins[max(cors, key=cors.get)] += 1
            total += 1
        rows[n] = {g: wins[g] / total for g in MATCH_GROUPS} if total else {}
    return pd.DataFrame(rows).T


def match_across_windows(panel: pd.DataFrame, terms: pd.DataFrame,
                         names: list[str]) -> pd.DataFrame:
    """Change the smoothing in step 1; does the match survive?"""
    rows = {}
    for w in C.TREND_WINDOWS_TESTED:
        shapes_w, _ = all_shapes(panel, window=w)
        m = match(shapes_w, terms, names)
        for n in names:
            if n in m.index:
                rows.setdefault(n, {})[f"{w}m"] = m.loc[n, "best_match"]
    out = pd.DataFrame(rows).T
    out["always_the_same"] = [row.nunique() == 1 for _, row in out.iterrows()]
    return out

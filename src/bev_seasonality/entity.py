"""Entity resolution: the same brand, queried two ways.

The largest single error in the first version of this analysis came from a
naming collision, not from a statistical choice. Measuring "Red Bull" as a
plain search term mixes the drink with the Formula One team, whose season
starts in March; measuring "Celsius" as a plain term mixes the drink with the
temperature unit, which people look up when it is cold.

Google Trends can query a disambiguated Freebase topic instead of a string,
so the two can be compared directly with the platform, the sample and the
estimator all held constant. Whatever differs is the entity.
"""
from __future__ import annotations

import pandas as pd

from . import config as C
from .harmonics import fit_profile
from .seasonality import detrend, seasonal_profile, spike_flags

# (label, resolved topic series, unresolved series)
PAIRS = [
    ("Red Bull", "Red Bull", "Red Bull [keyword]"),
    ("Red Bull", "Red Bull", "Red Bull [generic topic]"),
    ("Celsius", "Celsius", "Celsius [keyword]"),
    ("Monster Energy", "Monster Energy", "Monster [keyword]"),
]


def fit_one(s: pd.Series) -> dict:
    s = s.dropna()
    dec = detrend(s)
    prof = seasonal_profile(dec["resid"])
    flg = spike_flags(dec["resid"], prof)
    return fit_profile(seasonal_profile(dec["resid"][~flg]))


def compare(panel: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for brand, resolved, unresolved in PAIRS:
        if resolved not in panel or unresolved not in panel:
            continue
        a, b = fit_one(panel[resolved]), fit_one(panel[unresolved])
        if not a or not b:
            continue
        rows.append({
            "brand": brand,
            "unresolved_query": unresolved,
            "jan_resolved": a["jan_spike"],
            "jan_unresolved": b["jan_spike"],
            "jan_difference": b["jan_spike"] - a["jan_spike"],
            "amp_resolved": a["annual_amp"],
            "amp_unresolved": b["annual_amp"],
            "peak_resolved": C.MONTH_NAMES[int(round(a["annual_peak_month"])) % 12],
            "peak_unresolved": C.MONTH_NAMES[int(round(b["annual_peak_month"])) % 12],
            "sign_flip": (a["jan_spike"] > 0) != (b["jan_spike"] > 0),
        })
    return pd.DataFrame(rows).set_index("unresolved_query")

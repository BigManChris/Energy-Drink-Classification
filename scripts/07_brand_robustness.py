"""Which brand-level estimates are real, and which are one month."""
import _setup  # noqa: F401

import numpy as np

from bev_seasonality import config as C
from bev_seasonality import harmonics, seasonality, trends as T


def jan_spike_of(series):
    dd = seasonality.detrend(series.dropna())
    pr = seasonality.seasonal_profile(dd["resid"])
    fl = seasonality.spike_flags(dd["resid"], pr)
    return harmonics.fit_profile(seasonality.seasonal_profile(dd["resid"][~fl]))


def jan_by_window(series, win):
    s = series.dropna()
    log = np.log(s)
    tr = log.rolling(win, center=True, min_periods=max(4, win // 2)).median()
    rs = (log - tr).dropna()
    pr = rs.groupby(rs.index.month).median().reindex(range(1, 13))
    if pr.isna().any():
        return None
    return harmonics.fit_profile(pr - pr.mean())


def main() -> None:
    d = T.build(write=False)
    panel = d["panel"]
    brands = ["Celsius", "Alani Nu", "C4 Energy", "Monster Energy", "Red Bull",
              "protein shake"]

    out = ["BRAND-LEVEL ROBUSTNESS", "=" * 78, "",
           "A January term estimated from five or six Januaries can be one month",
           "wearing a trend coat. Two checks on every brand: the Januaries",
           "themselves with each year left out, and the sensitivity of the",
           "estimate to the detrend window. 'protein shake' is included as a",
           "term that should pass both.",
           "",
           "LEAVE ONE YEAR OUT", "-" * 78]
    rows = []
    for term in brands:
        if term not in panel:
            continue
        s = panel[term].dropna()
        dd = seasonality.detrend(s)
        jr = dd["resid"][dd["resid"].index.month == 1]
        base = jan_spike_of(s)
        loo = {y: jan_spike_of(s[s.index.year != y])["jan_spike"]
               for y in sorted({p.year for p in s.index})
               if len(s[s.index.year != y]) >= 36}
        out += [f"  {term}  ({len(s)} months, {len(jr)} Januaries)",
                "    residuals: " + "  ".join(f"{p.year}:{v:+.3f}" for p, v in jr.items()),
                f"    median January residual {float(jr.median()):+.4f}; "
                f"full-sample spike {base['jan_spike']:+.4f}"]
        if loo:
            out.append(f"    leave-one-out {min(loo.values()):+.4f} to {max(loo.values()):+.4f}   "
                       + "  ".join(f"-{y}:{v:+.3f}" for y, v in loo.items()))
        out.append("")
        rows.append({"term": term, "n_januaries": len(jr),
                     "median_jan_residual": float(jr.median()),
                     "jan_spike": base["jan_spike"],
                     "loo_min": min(loo.values()) if loo else np.nan,
                     "loo_max": max(loo.values()) if loo else np.nan})

    out += ["TREND-WINDOW SENSITIVITY", "-" * 78,
            f"The detrend uses a {C.TREND_WINDOW}-month centred rolling median. For a",
            "series growing several-fold inside the sample, trend and season are",
            "not separable at the January frequency and the estimate moves with",
            "the window. A term whose January sign flips across windows is not",
            "measurable by this method.", ""]
    for term in brands:
        if term not in panel:
            continue
        vals = [jan_by_window(panel[term], w) for w in C.TREND_WINDOWS_TESTED]
        vals = [v["jan_spike"] for v in vals if v]
        if not vals:
            continue
        verdict = "SIGN FLIPS" if min(vals) < 0 < max(vals) else "stable sign"
        out.append(f"  {term:16s} {min(vals):+.4f} to {max(vals):+.4f}  "
                   f"(spread {max(vals)-min(vals):.4f})  {verdict}")
        for r in rows:
            if r["term"] == term:
                r["win_min"], r["win_max"] = min(vals), max(vals)
                r["sign_flips"] = verdict == "SIGN FLIPS"

    growth = {}
    for term in ("Celsius", "Alani Nu"):
        if term in panel:
            s = panel[term].dropna()
            growth[term] = float(s.tail(6).mean() / s.head(6).mean())
    out += ["",
            "VERDICT", "-" * 78,
            "  Celsius     one month. The spike is January 2023, the series' own",
            "              all-time peak during its viral growth phase; the median",
            "              January residual is negative and the sign flips across",
            "              windows. Not usable.",
            f"  Alani Nu    not measurable. It grows {growth.get('Alani Nu', float('nan')):.1f}x inside its own",
            "              sample, so trend and season are confounded; the estimate",
            "              ranges across both signs on the window alone and its",
            "              annual amplitude is the lowest in the panel.",
            "  C4 Energy   negative, and the most gym-positioned energy brand here.",
            "  protein shake  stable and large across every check, as a real effect",
            "              should be."]

    import pandas as pd
    pd.DataFrame(rows).set_index("term").to_csv(C.DATA_PROC / "brand_robustness.csv")
    (C.RESULTS / "brand_robustness.txt").write_text("\n".join(out))
    print("\n".join(out[-12:]))


if __name__ == "__main__":
    main()

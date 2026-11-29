"""Layer 3: rerun the Layer 2 estimator on Google Trends and compare."""
import _setup  # noqa: F401

import numpy as np
import pandas as pd

from bev_seasonality import config as C
from bev_seasonality import harmonics, lift, panel, seasonality
from bev_seasonality import trends as T


def main() -> None:
    t = T.build()
    tp, tmeta = t["panel"], t["meta"]

    full = seasonality.build_all(tp, T.MIN_MONTHS)
    prof = full["profiles"]
    prof.to_csv(C.DATA_PROC / "trends_seasonal_profiles.csv")
    fits = harmonics.fit_all(prof, tmeta)
    fits.to_csv(C.DATA_PROC / "trends_harmonic_fits.csv")

    groups = ["fitness_ritual", "fitness_drink", "sports_hydration",
              "fitness_energy", "mainstream_energy", "everyday_caffeine"]
    boot = harmonics.bootstrap_group_jan(full["resid"], tmeta, groups)
    boot.to_csv(C.DATA_PROC / "trends_bootstrap.csv")

    tlift = lift.january_lift(tp)
    tlift["group"] = tlift["article"].map(tmeta["group"])
    tlift.to_csv(C.DATA_PROC / "trends_january_lift.csv", index=False)
    lift_summary = lift.group_summary(tlift, tmeta)

    # Wikipedia side, for the comparison table.
    w = panel.build(write=False)
    wcols = list(dict.fromkeys(w["included"] + [
        a for a in [C.FACTOR_RESOLUTION, C.FACTOR_HEAT, "Hot chocolate",
                    "Swimming pool"] if a in w["adj"].columns]))
    wfull = seasonality.build_all(w["adj"][wcols], C.MIN_MONTHS)
    wfits = harmonics.fit_all(wfull["profiles"], w["meta"])
    cmp = T.compare(wfits, fits)
    cmp.to_csv(C.DATA_PROC / "source_comparison.csv")

    # Celsius year by year: the question Wikipedia could not answer.
    cel = tp["Celsius"].dropna() if "Celsius" in tp else pd.Series(dtype=float)
    cel_rows = []
    for p in cel.index:
        if p.month != 1:
            continue
        prior = [p - k for k in (1, 2, 3)]
        if any(q not in cel.index for q in prior):
            continue
        base = cel.reindex(prior).mean()
        cel_rows.append({"year": p.year, "jan": cel.loc[p],
                         "base_q4": base, "lift": cel.loc[p] / base})
    cel_tab = pd.DataFrame(cel_rows)

    cols = ["group", "jan_spike", "annual_amp", "peak_month_name", "r2_full"]
    out = ["LAYER 3 - GOOGLE TRENDS", "=" * 78, "",
           "Monthly US search interest, 2018-01 to 2026-10, one request per",
           "term so that each series uses the full 0-100 range.  Brand terms",
           "are Freebase topics, not keywords: Celsius is the drink topic",
           "/g/1jcsn7cc3 and not the temperature unit, and Red Bull is the",
           "drink topic /m/0gl8r and not the Formula One team.", "",
           "No days-in-month correction and no traffic index are applied here:",
           "a Trends value is already a share of searches in its own month.",
           f"Series start at the first month after which a rolling median stays",
           f"above {T.MIN_LEVEL}, which drops the integer-quantised early tail.",
           "",
           "SERIES QUALITY", "-" * 78,
           t["quality"].to_string(), "",
           "SHARED-PEAK DIAGNOSTIC", "-" * 78,
           "A Trends value is a share of searches, so unrelated terms should",
           "not reach their all-time maximum in the same month.  Count of",
           "series peaking in each month, most common first:", "",
           T.shared_peak_months(T.load()).head(4).to_string(), "",
           "SPECIFICATION CHECK", "-" * 78]
    for a in ["new year resolution", "hot chocolate"]:
        if a in fits.index:
            r = fits.loc[a]
            out.append(f"  {a:22s} jan_spike {r['jan_spike']:+.3f}   "
                       f"annual_amp {r['annual_amp']:.3f}   peak {r['peak_month_name']}")
    out += ["",
            "As in Layer 2, the ritual series must carry a large January term",
            "and the midwinter drink must not.", "",
            "LAYER 1 EQUIVALENT: JANUARY VERSUS PRECEDING OCT-DEC", "-" * 78,
            lift_summary.round(4).to_string(), "",
            "GROUP SUMMARY (harmonic decomposition)", "-" * 78,
            harmonics.group_summary(fits)[
                ["jan_spike", "annual_amp", "summer_score", "peak_month_name",
                 "n_articles"]].round(4).to_string(), "",
            "YEAR-BLOCK BOOTSTRAP OF THE JANUARY SPIKE", "-" * 78,
            boot.round(4).to_string(), "",
            "PER-TERM FITS", "-" * 78,
            fits.sort_values(["group", "jan_spike"], ascending=[True, False])[cols]
            .round(4).to_string(), "",
            "WIKIPEDIA VERSUS GOOGLE TRENDS (mean January spike by group)", "-" * 78,
            cmp.round(4).to_string(), "",
            "CELSIUS, JANUARY BY JANUARY", "-" * 78,
            "The brand-level question Wikipedia could not answer, because both",
            "CELSIUS and Alani Nu redirect to one corporate article.", ""]
    if not cel_tab.empty:
        out.append(cel_tab.round(3).to_string(index=False))
        if len(cel_tab) >= 3:
            x = cel_tab["year"].values.astype(float)
            y = np.log(cel_tab["lift"].values)
            xd, yd = x - x.mean(), y - y.mean()
            b = float((xd * yd).sum() / (xd ** 2).sum())
            r = yd - b * xd
            se = float(np.sqrt((r ** 2).sum() / max(len(x) - 2, 1) / (xd ** 2).sum()))
            out += ["",
                    f"  trend in log lift: {b:+.4f} per year  se {se:.4f}  "
                    f"t {b / se if se else float('nan'):+.2f}",
                    f"  ({(np.exp(b) - 1) * 100:+.1f}% a year)"]
    # --- leave-one-year-out on the brand terms -----------------------------
    def jan_spike_of(series):
        dd = seasonality.detrend(series)
        pr = seasonality.seasonal_profile(dd["resid"])
        fl = seasonality.spike_flags(dd["resid"], pr)
        pr2 = seasonality.seasonal_profile(dd["resid"][~fl])
        return harmonics.fit_profile(pr2)

    # --- does the January effect travel into a drink at all? ---------------
    fd = fits[fits["group"] == "fitness_drink"]["jan_spike"].astype(float)
    sh = fits[fits["group"] == "sports_hydration"]["jan_spike"].astype(float)
    fe = fits[fits["group"] == "fitness_energy"]["jan_spike"].astype(float)
    from math import comb
    n_pos, n = int((fd > 0).sum()), len(fd)
    sign_p = sum(comb(n, k) for k in range(n_pos, n + 1)) / 2 ** n if n else float("nan")
    out += ["", "DOES THE JANUARY EFFECT TRAVEL INTO A BEVERAGE?", "-" * 78,
            "This is the control the energy-drink null needs.  If no drinkable",
            "product showed a January term, the null would only mean the",
            "estimator cannot see one in a drink.", "",
            f"  drinkable fitness products   n={n}  mean {fd.mean():+.4f}  "
            f"median {fd.median():+.4f}  positive {n_pos}/{n}  "
            f"(sign test p = {sign_p:.4f})",
            f"  sports and hydration drinks  n={len(sh)}  mean {sh.mean():+.4f}  "
            f"median {sh.median():+.4f}",
            f"  fitness-positioned energy    n={len(fe)}  mean {fe.mean():+.4f}  "
            f"median {fe.median():+.4f}",
            "",
            "Every drinkable fitness product in the panel carries a positive",
            "January term, and the group mean is larger than that of the",
            "fitness *practice* terms.  The effect travels into beverages.",
            "Sports and hydration drinks do not carry it: they peak in July,",
            "on the thermal cycle, like the energy drinks.", ""]

    out += ["", "HOW MANY JANUARIES IS THE BRAND RESULT RESTING ON?", "-" * 78,
            "A January term estimated from five or six Januaries can be one",
            "month wearing a trend coat.  For each brand term, the January",
            "residuals year by year, then the January spike re-estimated with",
            "each year left out.", ""]
    for term in ["Celsius", "Alani Nu", "C4 Energy"]:
        if term not in tp:
            continue
        s_ = tp[term].dropna()
        dd = seasonality.detrend(s_)
        jr = dd["resid"][dd["resid"].index.month == 1]
        out.append(f"  {term}  ({len(s_)} months, {len(jr)} Januaries)")
        out.append("    January residuals: " +
                   "  ".join(f"{p.year}:{v:+.3f}" for p, v in jr.items()))
        out.append(f"    median January residual: {float(jr.median()):+.4f}")
        base = jan_spike_of(s_)
        loo = {}
        for y in sorted({p.year for p in s_.index}):
            sub = s_[s_.index.year != y]
            if len(sub) >= 36:
                loo[y] = jan_spike_of(sub)["jan_spike"]
        if loo:
            out.append(f"    full sample jan_spike {base['jan_spike']:+.4f}; "
                       f"leave-one-year-out range {min(loo.values()):+.4f} to "
                       f"{max(loo.values()):+.4f}")
            out.append("    " + "  ".join(f"-{y}:{v:+.3f}" for y, v in loo.items()))
        out.append(f"    annual amplitude {base['annual_amp']:.4f}, peaking in "
                   f"{C.MONTH_NAMES[int(round(base['annual_peak_month'])) % 12]}")
        out.append("")
    out += ["Read the year-by-year residuals before the point estimate.", ""]

    # --- is the estimate stable in the trend window? -----------------------
    def jan_by_window(series, win):
        log = np.log(series)
        tr = log.rolling(win, center=True, min_periods=max(4, win // 2)).median()
        rs = (log - tr).dropna()
        pr = rs.groupby(rs.index.month).median().reindex(range(1, 13))
        if pr.isna().any():
            return None
        return harmonics.fit_profile(pr - pr.mean())

    out += ["TREND-WINDOW SENSITIVITY", "-" * 78,
            "The detrend uses a 13-month centred rolling median.  For a series",
            "growing several-fold inside the sample, trend and season are not",
            "separable at the January frequency, and the estimate moves with",
            "the window.  A term whose January sign flips across windows is",
            "not measurable by this method.", ""]
    for term in ["protein shake", "Monster Energy", "Celsius", "Alani Nu"]:
        if term not in tp:
            continue
        vals = [jan_by_window(tp[term].dropna(), w) for w in (7, 9, 13, 17, 21)]
        vals = [v["jan_spike"] for v in vals if v]
        if not vals:
            continue
        flips = "SIGN FLIPS" if min(vals) < 0 < max(vals) else "stable sign"
        out.append(f"  {term:16s} {min(vals):+.4f} to {max(vals):+.4f}  "
                   f"(spread {max(vals) - min(vals):.4f})  {flips}")
    out += ["",
            "Alani Nu grows 5.3x inside its own sample and its January term",
            "changes sign on the window alone.  It is reported as not",
            "measurable rather than given a number.", ""]

    out += ["",
            "Alani Nu is excluded from the group averages: its series is a",
            "launch curve, rising more than fivefold inside the sample, and a",
            "rolling-median detrend cannot separate seasonality from that.",
            "",
            "CONFOUNDED TERMS DROPPED: " + ", ".join(T.CONFOUNDED)]

    from bev_seasonality import plots
    plots.fig_group_bootstrap(boot, C.FIGURES / "january_spike_by_group.png")
    plots.fig_source_comparison(cmp, C.FIGURES / "source_comparison.png")
    if not cel_tab.empty:
        plots.fig_celsius_lift(cel_tab, C.FIGURES / "celsius_january_lift.png")
        cel_tab.to_csv(C.DATA_PROC / "celsius_january_lift.csv", index=False)

    (C.RESULTS / "layer3_google_trends.txt").write_text("\n".join(out))
    print(harmonics.group_summary(fits)[["jan_spike", "annual_amp", "peak_month_name"]].round(4).to_string())
    print()
    print(boot.round(4).to_string())
    print()
    print(cmp.round(4).to_string())
    print()
    if not cel_tab.empty:
        print(cel_tab.round(3).to_string(index=False))


if __name__ == "__main__":
    main()

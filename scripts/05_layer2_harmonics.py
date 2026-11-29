"""Layer 2 (primary): smooth annual cycle versus a January-specific spike.

Also records the specification that was tried first and rejected -- projecting
each profile onto the seasonal shape of the "New Year's resolution" article --
because the rejection is itself a result worth keeping.
"""
import _setup  # noqa: F401

import numpy as np
import pandas as pd

from bev_seasonality import config as C
from bev_seasonality import factors, harmonics, panel, seasonality


def welch(a: pd.Series, b: pd.Series) -> tuple[float, float, float]:
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    t = (a.mean() - b.mean()) / np.sqrt(va + vb)
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    return a.mean() - b.mean(), t, df


def main() -> None:
    d = panel.build(write=False)
    adj, meta = d["adj"], d["meta"]
    cols = list(dict.fromkeys(d["included"] + [
        a for a in [C.FACTOR_RESOLUTION, C.FACTOR_HEAT, "Hot chocolate",
                    "Swimming pool"] if a in adj.columns]))
    full = seasonality.build_all(adj[cols], C.MIN_MONTHS)
    prof = full["profiles"]

    fits = harmonics.fit_all(prof, meta)
    fits.to_csv(C.DATA_PROC / "harmonic_fits.csv")
    gs = harmonics.group_summary(fits)
    gs.to_csv(C.DATA_PROC / "harmonic_group_summary.csv")

    groups = ["mainstream_energy", "everyday_caffeine", "soft_drinks",
              "fitness_ritual"]
    boot = harmonics.bootstrap_group_jan(full["resid"], meta, groups)
    boot.to_csv(C.DATA_PROC / "harmonic_bootstrap.csv")

    # Robustness: drop the articles with a known non-product driver.
    keep = [a for a in d["included"] if a not in C.CONFOUNDED]
    rob_fits = fits.loc[[a for a in fits.index if a in keep]]
    rob = rob_fits.groupby("group")["jan_spike"].agg(["size", "mean", "median"])

    short_cols = [a for a in adj.columns
                  if a not in d["included"]
                  and adj[a].notna().sum() >= C.MIN_MONTHS_SHORT]
    short_fits = pd.DataFrame()
    if short_cols:
        sp = seasonality.build_all(adj[short_cols], C.MIN_MONTHS_SHORT)["profiles"]
        short_fits = harmonics.fit_all(sp, meta)
        short_fits.to_csv(C.DATA_PROC / "harmonic_fits_short.csv")

    cols_show = ["group", "jan_spike", "annual_amp", "peak_month_name",
                 "semiannual_amp", "r2_full", "jan_share_of_r2"]
    out = ["LAYER 2 (PRIMARY) - ANNUAL CYCLE VERSUS JANUARY SPIKE", "=" * 78, "",
           "seasonal(m) = c + a1 cos(2pi m/12) + b1 sin(2pi m/12)",
           "                + a2 cos(4pi m/12) + b2 sin(4pi m/12)",
           "                + g 1[m = Jan] + e(m)",
           "",
           "The harmonics absorb anything smooth, so g is the part of January",
           "that weather-shaped seasonality cannot explain: the ritual term.",
           "annual_amp = sqrt(a1^2 + b1^2); peak month is the phase of the",
           "first harmonic.  Fitted by Huber M-regression on 12 points.",
           "",
           "SPECIFICATION CHECK", "-" * 78,
           "The estimator is only credible if it puts winter in the smooth term",
           "and ritual in the January term.  Read these four rows first:", ""]
    for a in ["New Year's resolution", "Hot chocolate", "Air conditioning",
              "Swimming pool"]:
        if a in fits.index:
            r = fits.loc[a]
            out.append(f"  {a:24s} jan_spike {r['jan_spike']:+.3f}   "
                       f"annual_amp {r['annual_amp']:.3f}   "
                       f"peak {r['peak_month_name']}")
    out += ["",
            "Hot chocolate is a midwinter drink with no ritual component, and",
            "its January term is near zero while its annual amplitude is large.",
            "The resolution article is the reverse.  The split works.", "",
            "GROUP SUMMARY", "-" * 78, gs.round(4).to_string(), "",
            "YEAR-BLOCK BOOTSTRAP OF THE GROUP JANUARY SPIKE", "-" * 78,
            f"{C.BOOT_REPS} replications, whole calendar years resampled.", "",
            boot.round(4).to_string(), "",
            "GROUP CONTRASTS (Welch t on article-level January spikes)", "-" * 78]
    js = fits[fits["group"].isin(groups)]
    pairs = [("fitness_ritual", "mainstream_energy"),
             ("fitness_ritual", "everyday_caffeine"),
             ("everyday_caffeine", "mainstream_energy")]
    for g1, g2 in pairs:
        a = js.loc[js["group"] == g1, "jan_spike"].astype(float)
        b = js.loc[js["group"] == g2, "jan_spike"].astype(float)
        if len(a) > 1 and len(b) > 1:
            diff, t, df = welch(a, b)
            out.append(f"  {g1:18s} - {g2:18s} diff {diff:+.4f}  t {t:+.2f}  df ~ {df:.1f}")

    out += ["", "ROBUSTNESS: CONFOUNDED ARTICLES DROPPED", "-" * 78,
            "Dropped: " + ", ".join(C.CONFOUNDED), "",
            rob.round(4).to_string(), "",
            "PER-ARTICLE FITS", "-" * 78,
            fits.sort_values(["group", "jan_spike"], ascending=[True, False])[cols_show]
            .round(4).to_string()]

    if not short_fits.empty:
        out += ["", "SHORT-SAMPLE ARTICLES (flagged; fewer than "
                f"{C.MIN_MONTHS} months)", "-" * 78,
                short_fits[cols_show].round(4).to_string(),
                "",
                "'Celsius Holdings' covers both CELSIUS and Alani Nu, which",
                "redirect to it, and it is a corporate article: its traffic",
                "responds to earnings and deal news, not only to thirst.  It is",
                "reported for completeness and should not be read as a consumer",
                "demand series."]

    # --- the rejected specification, kept on the record --------------------
    F = factors.build_factors(prof)
    load = factors.loadings(prof, F, meta)
    out += ["", "", "APPENDIX - THE SPECIFICATION THAT WAS REJECTED", "=" * 78,
            "",
            "First attempt: seasonal(i,m) = b_res R(m) + b_heat H(m) + c,",
            f"with R the seasonal profile of '{C.FACTOR_RESOLUTION}' and H that",
            f"of '{C.FACTOR_HEAT}' orthogonalised against R.",
            "",
            "It fails because resolutions peak in the same weeks as the cold.",
            "Under that specification the top loadings on the supposed",
            "'resolution' factor are:", ""]
    top = load.sort_values("b_resolution", ascending=False).head(6)
    for a, r in top.iterrows():
        out.append(f"  {a:24s} b_res {r['b_resolution']:+.4f}  ({r['group']})")
    out += ["",
            "Hot chocolate and tea rank with the gym articles, which is the",
            "signature of a factor that is measuring winter.  The harmonic",
            "specification above replaces it.", "",
            load.sort_values("b_resolution", ascending=False).round(4).to_string()]

    (C.RESULTS / "layer2_harmonics.txt").write_text("\n".join(out))
    print(gs.round(3).to_string())
    print()
    print(boot.round(4).to_string())


if __name__ == "__main__":
    main()

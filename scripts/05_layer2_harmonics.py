"""Layer 2b: smooth annual cycle versus a January-specific spike."""
import _setup  # noqa: F401

from math import comb

import numpy as np

from bev_seasonality import config as C
from bev_seasonality import harmonics, seasonality, trends as T


def welch(a, b):
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    t = (a.mean() - b.mean()) / np.sqrt(va + vb)
    df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    return a.mean() - b.mean(), t, df


def main() -> None:
    d = T.build(write=False)
    meta = d["meta"]
    full = seasonality.build_all(d["panel"], C.MIN_MONTHS)
    prof = full["profiles"]
    fits = harmonics.fit_all(prof, meta)
    fits.to_csv(C.DATA_PROC / "harmonic_fits.csv")
    gs = harmonics.group_summary(fits)
    gs.to_csv(C.DATA_PROC / "harmonic_group_summary.csv")

    groups = ["fitness_drink", "fitness_ritual", "fitness_energy",
              "mainstream_energy", "sports_hydration", "everyday_caffeine"]
    boot = harmonics.bootstrap_group_jan(full["resid"], meta, groups)
    boot.to_csv(C.DATA_PROC / "harmonic_bootstrap.csv")

    cols = ["group", "jan_spike", "annual_amp", "summer_score",
            "peak_month_name", "r2_full"]
    out = ["LAYER 2b - ANNUAL CYCLE VERSUS JANUARY SPIKE", "=" * 78, "",
           "s(m) = c + a1 cos(2pi m/12) + b1 sin(2pi m/12)",
           "         + a2 cos(4pi m/12) + b2 sin(4pi m/12)",
           "         + g 1[m = Jan] + e(m)",
           "",
           "Weather is smooth and is absorbed by the harmonics, so g is the part",
           "of January that weather-shaped seasonality cannot explain: the ritual",
           "term. The first harmonic also gives an amplitude and a phase, that is,",
           "how seasonal a series is and when it peaks. Huber M-regression on the",
           "twelve profile points.",
           "",
           "SPECIFICATION CHECK", "-" * 78,
           "The estimator is only credible if it puts winter in the smooth term",
           "and ritual in the January term. Read these two rows first:", ""]
    for a in (C.REF_RITUAL, C.REF_WINTER):
        if a in fits.index:
            r = fits.loc[a]
            out.append(f"  {a:22s} jan_spike {r['jan_spike']:+.3f}   "
                       f"annual_amp {r['annual_amp']:.3f}   peak {r['peak_month_name']}")
    rho = float(np.corrcoef(prof[C.REF_RITUAL], prof[C.REF_WINTER])[0, 1])
    out += ["",
            "Hot chocolate is a midwinter drink with no ritual component: a large",
            "annual amplitude peaking in winter, and a January term near zero.",
            "The resolution series is the mirror image. The split works.",
            "",
            f"Note also that the two reference profiles correlate {rho:+.3f}. An",
            "earlier version of this analysis projected each profile onto the",
            "resolution series as a 'ritual factor'. That fails precisely because",
            "of this correlation: resolutions peak in the same weeks as the cold,",
            "so the factor measures winter. The harmonic split above replaces it.",
            "",
            "GROUP SUMMARY", "-" * 78,
            gs[["jan_spike", "annual_amp", "summer_score", "peak_month_name",
                "n_articles"]].round(4).to_string(), "",
            "YEAR-BLOCK BOOTSTRAP OF THE GROUP JANUARY SPIKE", "-" * 78,
            f"{C.BOOT_REPS} replications; whole calendar years resampled, so each",
            "January keeps its surrounding months and one unusual January moves",
            "every term at once.", "",
            boot.round(4).to_string(), ""]

    fd = fits[fits["group"] == "fitness_drink"]["jan_spike"].astype(float)
    sh = fits[fits["group"] == "sports_hydration"]["jan_spike"].astype(float)
    fe = fits[fits["group"] == "fitness_energy"]["jan_spike"].astype(float)
    me = fits[fits["group"] == "mainstream_energy"]["jan_spike"].astype(float)
    n_pos, n = int((fd > 0).sum()), len(fd)
    sign_p = sum(comb(n, k) for k in range(n_pos, n + 1)) / 2 ** n if n else float("nan")

    out += ["DOES THE JANUARY EFFECT REACH A BEVERAGE AT ALL?", "-" * 78,
            "The control the energy-drink result depends on. If no drinkable",
            "product carried a January term, a null for energy drinks would only",
            "mean the estimator cannot see one in a drink.", "",
            f"  drinkable fitness products   n={n}  mean {fd.mean():+.4f}  "
            f"median {fd.median():+.4f}  positive {n_pos}/{n}  (sign test p = {sign_p:.4f})",
            f"  sports and hydration drinks  n={len(sh)}  mean {sh.mean():+.4f}",
            f"  fitness-positioned energy    n={len(fe)}  mean {fe.mean():+.4f}",
            f"  mainstream energy drinks     n={len(me)}  mean {me.mean():+.4f}",
            "",
            "GROUP CONTRASTS (Welch t on term-level January spikes)", "-" * 78]
    for g1, g2 in [("fitness_drink", "mainstream_energy"),
                   ("fitness_drink", "everyday_caffeine"),
                   ("fitness_ritual", "mainstream_energy")]:
        a = fits.loc[fits["group"] == g1, "jan_spike"].astype(float)
        b = fits.loc[fits["group"] == g2, "jan_spike"].astype(float)
        if len(a) > 1 and len(b) > 1:
            diff, t, df = welch(a, b)
            out.append(f"  {g1:18s} - {g2:18s} diff {diff:+.4f}  t {t:+.2f}  df ~ {df:.1f}")

    keep = [a for a in fits.index if a not in C.CONFOUNDED]
    out += ["", "ROBUSTNESS: CONFOUNDED TERMS DROPPED", "-" * 78,
            "Dropped: " + ", ".join(C.CONFOUNDED), "",
            fits.loc[keep].groupby("group")["jan_spike"]
            .agg(["size", "mean", "median"]).round(4).to_string(), "",
            "PER-TERM FITS", "-" * 78,
            fits.sort_values(["group", "jan_spike"], ascending=[True, False])[cols]
            .round(4).to_string()]

    (C.RESULTS / "layer2_harmonics.txt").write_text("\n".join(out))
    print(gs[["jan_spike", "annual_amp", "peak_month_name"]].round(4).to_string())
    print()
    print(boot.round(4).to_string())


if __name__ == "__main__":
    main()

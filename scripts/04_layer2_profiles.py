"""Layer 2a: detrended, spike-robust seasonal profiles."""
import _setup  # noqa: F401

from bev_seasonality import config as C
from bev_seasonality import seasonality, trends as T


def main() -> None:
    d = T.build(write=False)
    meta = d["meta"]
    full = seasonality.build_all(d["panel"], C.MIN_MONTHS)
    full["profiles"].to_csv(C.DATA_PROC / "seasonal_profiles.csv")
    full["resid"].to_csv(C.DATA_PROC / "seasonal_residuals.csv")
    full["stats"].to_csv(C.DATA_PROC / "seasonal_stats.csv")

    stats = full["stats"].copy()
    stats["group"] = [meta["group"].get(a) for a in stats.index]
    stats["peak"] = [C.MONTH_NAMES[int(m) - 1] for m in stats["peak_month"]]
    cols = ["group", "n_months", "n_spikes", "amplitude", "jan_index",
            "jul_index", "peak", "seasonal_r2"]

    out = ["LAYER 2a - SEASONAL PROFILES", "=" * 78, "",
           f"log interest is detrended with a {C.TREND_WINDOW}-month centred rolling",
           "median. The seasonal index of a month is the MEDIAN residual for that",
           "calendar month; a point more than log(2.5) from its own month's index",
           "is flagged as a spike and the profile re-estimated without it.",
           "",
           "The order matters. Taking the median by calendar month first means a",
           "spike that recurs every year survives as seasonality, while a one-off",
           "news event does not.",
           "",
           "PER-TERM SUMMARY", "-" * 78,
           stats.sort_values(["group", "jan_index"], ascending=[True, False])[cols]
           .round(4).to_string(), "",
           "GROUP AVERAGE PROFILE (log points x100)", "-" * 78,
           "group".ljust(20) + "".join(m.rjust(7) for m in C.MONTH_NAMES)]

    prof = full["profiles"]
    for g in C.GROUP_ORDER:
        cs = [a for a in prof.columns if meta["group"].get(a) == g]
        if cs:
            vals = (prof[cs].mean(axis=1) * 100).round(1).tolist()
            out.append(g.ljust(20) + "".join(f"{v:7.1f}" for v in vals))

    (C.RESULTS / "layer2_profiles.txt").write_text("\n".join(out))
    print(stats[cols].round(3).head(10).to_string())


if __name__ == "__main__":
    main()

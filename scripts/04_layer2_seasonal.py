"""Layer 2: detrended, spike-robust seasonal profiles for every article."""
import _setup  # noqa: F401

from bev_seasonality import config as C
from bev_seasonality import panel, seasonality


def main() -> None:
    d = panel.build(write=False)
    adj, meta = d["adj"], d["meta"]

    full = seasonality.build_all(adj[d["included"]], C.MIN_MONTHS)
    short_cols = [a for a in adj.columns
                  if a not in d["included"]
                  and adj[a].notna().sum() >= C.MIN_MONTHS_SHORT]
    short = seasonality.build_all(adj[short_cols], C.MIN_MONTHS_SHORT) if short_cols else None

    full["profiles"].to_csv(C.DATA_PROC / "seasonal_profiles.csv")
    full["resid"].to_csv(C.DATA_PROC / "seasonal_residuals.csv")
    full["stats"].to_csv(C.DATA_PROC / "seasonal_stats.csv")
    if short is not None:
        short["profiles"].to_csv(C.DATA_PROC / "seasonal_profiles_short.csv")
        short["stats"].to_csv(C.DATA_PROC / "seasonal_stats_short.csv")

    stats = full["stats"].copy()
    stats["group"] = [meta["group"].get(a) for a in stats.index]
    stats["peak"] = [C.MONTH_NAMES[int(m) - 1] for m in stats["peak_month"]]
    stats["trough"] = [C.MONTH_NAMES[int(m) - 1] for m in stats["trough_month"]]
    cols = ["group", "n_months", "n_spikes", "amplitude", "jan_index",
            "jul_index", "peak", "trough", "seasonal_r2", "resid_sd_clean"]

    out = ["LAYER 2 - SEASONAL PROFILES", "=" * 78, "",
           "log views/day is detrended with a 13-month centred rolling median.",
           "The seasonal index for a month is the median residual for that",
           "calendar month; a point more than log(2.5) from its own month's",
           "index is flagged as a news spike and the index is re-estimated",
           "without it.  Recurring spikes (yoga in June) therefore survive,",
           "one-off news spikes do not.", "",
           "PER-ARTICLE SUMMARY", "-" * 78,
           stats.sort_values(["group", "jan_index"], ascending=[True, False])[cols]
           .round(4).to_string(), "",
           "GROUP AVERAGE PROFILE (log points x100)", "-" * 78]

    prof = full["profiles"]
    rows = []
    for g in C.GROUP_ORDER:
        cs = [a for a in prof.columns if meta["group"].get(a) == g]
        if cs:
            rows.append((g, (prof[cs].mean(axis=1) * 100).round(1).tolist()))
    header = "group".ljust(20) + "".join(m.rjust(7) for m in C.MONTH_NAMES)
    out.append(header)
    for g, vals in rows:
        out.append(g.ljust(20) + "".join(f"{v:7.1f}" for v in vals))

    if short is not None:
        out += ["", "SHORT-SAMPLE ARTICLES", "-" * 78]
        ss = short["stats"].copy()
        ss["group"] = [meta["group"].get(a) for a in ss.index]
        out.append(ss[["group", "n_months", "n_spikes", "amplitude", "jan_index",
                       "resid_sd_clean"]].round(4).to_string())
        out += ["",
                "Note on 'Celsius Holdings': this is a corporate article, so its",
                "month-to-month variation is driven by investor news as much as by",
                "consumer interest.  Compare resid_sd_clean with the consumer brand",
                "articles above before reading anything seasonal into it."]

    (C.RESULTS / "layer2_seasonal_profiles.txt").write_text("\n".join(out))
    print(stats[cols].round(3).head(12).to_string())


if __name__ == "__main__":
    main()

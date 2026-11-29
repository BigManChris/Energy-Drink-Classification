"""Layer 1: the January lift, raw and traffic-adjusted, plus the trend test."""
import _setup  # noqa: F401

import pandas as pd

from bev_seasonality import config as C
from bev_seasonality import lift, panel


def main() -> None:
    d = panel.build(write=False)
    meta, vpd, adj = d["meta"], d["vpd"], d["adj"]
    incl = d["included"]
    short = [a for a in vpd.columns
             if a not in incl and vpd[a].notna().sum() >= C.MIN_MONTHS_SHORT]

    raw_l = lift.january_lift(vpd[incl])
    adj_l = lift.january_lift(adj[incl])
    adj_l.to_csv(C.DATA_PROC / "january_lift_adjusted.csv", index=False)
    raw_l.to_csv(C.DATA_PROC / "january_lift_raw.csv", index=False)

    sum_raw = lift.group_summary(raw_l, meta)
    sum_adj = lift.group_summary(adj_l, meta)
    trend = lift.trend_in_lift(adj_l, meta)

    short_l = lift.january_lift(adj[short]) if short else pd.DataFrame()

    out = ["LAYER 1 - JANUARY LIFT", "=" * 78, "",
           "lift(i,y) = views/day in Jan of year y, divided by the mean over",
           "            Oct-Dec of year y-1.  Counts are per day, so the length",
           "            of February never enters.",
           "",
           "RAW SERIES (what a naive calculation gives)", "-" * 78,
           sum_raw.round(4).to_string(), "",
           "TRAFFIC-ADJUSTED SERIES (read this one)", "-" * 78,
           sum_adj.round(4).to_string(), "",
           "Standard errors are clustered by year: articles share whatever",
           "happened to Wikipedia in a given January.",
           "",
           "IS THE JANUARY PREMIUM NARROWING?", "-" * 78,
           "log lift(i,y) = a_i + b (y - y0) + e, article fixed effects,",
           "SEs clustered by year.  b < 0 means the premium is shrinking.", "",
           trend.round(4).to_string(), ""]

    if not short_l.empty:
        s2 = short_l.copy()
        s2["group"] = s2["article"].map(meta["group"])
        out += ["SHORT-SAMPLE ARTICLES (below the inclusion filter; read with care)",
                "-" * 78,
                s2[["article", "group", "year", "lift"]].round(3).to_string(index=False),
                ""]

    by_article = adj_l.groupby("article")["lift"].agg(["count", "mean", "median"])
    by_article["group"] = [meta["group"].get(a) for a in by_article.index]
    out += ["PER-ARTICLE MEAN LIFT (traffic-adjusted)", "-" * 78,
            by_article.sort_values(["group", "mean"], ascending=[True, False])
            .round(3).to_string()]

    (C.RESULTS / "layer1_january_lift.txt").write_text("\n".join(out))
    sum_adj.to_csv(C.DATA_PROC / "layer1_group_summary.csv")
    trend.to_csv(C.DATA_PROC / "layer1_trend.csv")
    print(sum_adj.round(3).to_string())
    print()
    print(trend.round(4).to_string())


if __name__ == "__main__":
    main()

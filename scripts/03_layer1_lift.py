"""Layer 1: the naive January lift, and why it misleads."""
import _setup  # noqa: F401

import numpy as np
import pandas as pd

from bev_seasonality import config as C
from bev_seasonality import lift, trends as T


def main() -> None:
    d = T.build(write=False)
    meta = d["meta"]
    terms = T.analysis_terms(d)
    tab = lift.january_lift(d["panel"][terms])
    tab.to_csv(C.DATA_PROC / "january_lift.csv", index=False)

    summary = lift.group_summary(tab, meta)
    trend = lift.trend_in_lift(tab, meta)
    summary.to_csv(C.DATA_PROC / "layer1_group_summary.csv")
    trend.to_csv(C.DATA_PROC / "layer1_trend.csv")

    out = ["LAYER 1 - THE NAIVE JANUARY LIFT", "=" * 78, "",
           "lift(i,y) = interest in January of year y, divided by the mean over",
           "            October-December of year y-1.",
           "",
           "This is the measure an analyst reaches for first. It conflates trend",
           "with season: a series that is growing has lift > 1 whatever its",
           "seasonality, and a decelerating one has lift falling toward 1 with no",
           "change in behaviour at all. Layer 2 exists because of that.",
           "",
           "BY GROUP", "-" * 78,
           "Standard errors clustered by year: every term shares whatever",
           "happened in a given January.", "",
           summary.round(4).to_string(), "",
           "IS THE LIFT NARROWING?", "-" * 78,
           "log lift(i,y) = a_i + b (y - y0) + e, term fixed effects, SEs",
           "clustered by year.", "",
           trend.round(4).to_string(), "",
           "WHY THIS MEASURE CANNOT BE TRUSTED: CELSIUS YEAR BY YEAR", "-" * 78]

    cel = tab[tab["article"] == "Celsius"][["year", "jan", "base_q4", "lift"]]
    if not cel.empty:
        out.append(cel.round(3).to_string(index=False))
        x = cel["year"].values.astype(float)
        y = np.log(cel["lift"].values)
        xd, yd = x - x.mean(), y - y.mean()
        b = float((xd * yd).sum() / (xd ** 2).sum())
        r = yd - b * xd
        se = float(np.sqrt((r ** 2).sum() / max(len(x) - 2, 1) / (xd ** 2).sum()))
        out += ["",
                f"  trend in log lift {b:+.4f} per year ({(np.exp(b)-1)*100:+.1f}%/yr), "
                f"se {se:.4f}, t {b/se:+.2f}",
                "",
                "Celsius's lift falls every year after 2023. That is not a fading",
                "ritual: the brand's growth decelerated over exactly those years,",
                "and the ratio contains the trend. Layer 2 removes it."]
    cel.to_csv(C.DATA_PROC / "celsius_january_lift.csv", index=False)

    byterm = tab.groupby("article")["lift"].agg(["count", "mean", "median"])
    byterm["group"] = [meta["group"].get(a) for a in byterm.index]
    out += ["", "PER-TERM MEAN LIFT", "-" * 78,
            byterm.sort_values(["group", "mean"], ascending=[True, False])
            .round(3).to_string()]

    (C.RESULTS / "layer1_january_lift.txt").write_text("\n".join(out))
    print(summary.round(3).to_string())


if __name__ == "__main__":
    main()

"""Produce every figure used in the report."""
import _setup  # noqa: F401

import pandas as pd

from bev_seasonality import config as C
from bev_seasonality import harmonics, lift, panel, plots, seasonality


def main() -> None:
    d = panel.build(write=False)
    adj, meta = d["adj"], d["meta"]
    cols = list(dict.fromkeys(d["included"] + [
        a for a in [C.FACTOR_RESOLUTION, C.FACTOR_HEAT, "Hot chocolate",
                    "Swimming pool"] if a in adj.columns]))
    full = seasonality.build_all(adj[cols], C.MIN_MONTHS)
    prof = full["profiles"]
    fits = harmonics.fit_all(prof, meta)
    # The reference articles anchor the reader's eye but dwarf the drinks, so
    # the scatter and the bar chart use the drinks and fitness series only.
    drinks = fits.loc[[a for a in fits.index
                       if fits.loc[a, "group"] != "reference"]]

    adj_l = lift.january_lift(adj[d["included"]])
    summary = lift.group_summary(adj_l, meta)
    roll = pd.read_csv(C.DATA_PROC / "rolling_jan_spike.csv", parse_dates=["mid"])

    plots.fig_method_flowchart(C.FIGURES / "method_flowchart.png")
    plots.fig_traffic_index(d["traffic_index"], C.FIGURES / "traffic_index.png")
    plots.fig_example_series(
        adj, ["Creatine", "Monster Energy", "Coffee", "New Year's resolution"],
        C.FIGURES / "example_series.png")
    plots.fig_lift_by_group(summary, C.FIGURES / "january_lift_by_group.png")
    plots.fig_seasonal_profiles(
        prof, meta,
        ["fitness_ritual", "mainstream_energy", "everyday_caffeine", "soft_drinks"],
        C.FIGURES / "seasonal_profiles.png")
    plots.fig_seasonal_map(drinks, C.FIGURES / "seasonal_map.png")
    plots.fig_jan_spike_bars(drinks, C.FIGURES / "january_spike_by_article.png")
    plots.fig_rolling(roll, C.FIGURES / "rolling_january_spike.png")
    plots.fig_heatmap(prof, meta, C.FIGURES / "seasonal_heatmap.png")
    print("figures written to", C.FIGURES)


if __name__ == "__main__":
    main()

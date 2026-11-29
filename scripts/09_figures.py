"""Produce every figure used in the report."""
import _setup  # noqa: F401

import pandas as pd

from bev_seasonality import config as C
from bev_seasonality import entity, harmonics, lift, plots, seasonality, trends as T


def main() -> None:
    d = T.build(write=False)
    panel, meta = d["panel"], d["meta"]
    full = seasonality.build_all(panel, C.MIN_MONTHS)
    prof = full["profiles"]
    fits = harmonics.fit_all(prof, meta)
    drinks = fits.loc[[a for a in fits.index
                       if fits.loc[a, "group"] not in ("reference", "entity_check")]]

    tab = lift.january_lift(panel[T.analysis_terms(d)])
    summary = lift.group_summary(tab, meta)
    boot = pd.read_csv(C.DATA_PROC / "harmonic_bootstrap.csv", index_col=0)
    roll = pd.read_csv(C.DATA_PROC / "rolling_jan_spike.csv", parse_dates=["mid"])
    cel = pd.read_csv(C.DATA_PROC / "celsius_january_lift.csv")

    plots.fig_method_flowchart(C.FIGURES / "method_flowchart.png")
    plots.fig_example_series(
        panel, ["protein shake", "Celsius", "coffee", "new year resolution"],
        C.FIGURES / "example_series.png")
    plots.fig_lift_by_group(summary, C.FIGURES / "january_lift_by_group.png")
    plots.fig_seasonal_profiles(
        prof, meta,
        ["fitness_drink", "fitness_ritual", "mainstream_energy",
         "everyday_caffeine", "sports_hydration"],
        C.FIGURES / "seasonal_profiles.png")
    plots.fig_group_bootstrap(boot, C.FIGURES / "january_spike_by_group.png")
    plots.fig_seasonal_map(drinks, C.FIGURES / "seasonal_map.png")
    plots.fig_jan_spike_bars(drinks, C.FIGURES / "january_spike_by_term.png")
    plots.fig_entity_check(entity.compare(panel), C.FIGURES / "entity_check.png")
    plots.fig_rolling(roll, C.FIGURES / "rolling_january_spike.png")
    plots.fig_celsius_lift(cel, C.FIGURES / "celsius_january_lift.png")
    plots.fig_heatmap(prof, meta, C.FIGURES / "seasonal_heatmap.png")
    print("figures written to", C.FIGURES)


if __name__ == "__main__":
    main()

"""Step 3 of 3: draw the figures."""
import _setup  # noqa: F401

import pandas as pd

from bev_seasonality import config as C
from bev_seasonality import data, model, plots


def main() -> None:
    d = data.build(write=False)
    results, shapes, leftovers = model.fit_all(d["panel"], d["terms"])
    drinks = results[results["group"] != "reference"]
    conf = pd.read_csv(C.DATA_PROC / "confidence.csv", index_col=0)

    plots.fig_how_it_works(C.FIGURES / "1_how_it_works.png")
    plots.fig_group_shapes(
        shapes, d["terms"],
        ["fitness_drink", "fitness_ritual", "mainstream_energy",
         "everyday_caffeine", "sports_hydration"],
        C.FIGURES / "2_group_shapes.png")
    plots.fig_new_year_bump(conf, C.FIGURES / "3_new_year_bump.png")
    plots.fig_map(drinks, C.FIGURES / "4_weather_vs_new_year.png")
    plots.fig_term_bumps(drinks, C.FIGURES / "5_every_term.png")

    brands = ["Celsius", "Alani Nu", "C4 Energy"]
    plots.fig_shape_match(
        model.match_shapes(shapes, d["terms"], brands),
        model.match_stability(leftovers, shapes, d["terms"], brands),
        model.MATCH_GROUPS, C.FIGURES / "6_which_group.png")
    print("figures written to", C.FIGURES)


if __name__ == "__main__":
    main()

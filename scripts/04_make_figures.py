"""Step 3 of 3: draw the figures."""
import _setup  # noqa: F401

from bev_seasonality import config as C
from bev_seasonality import data, model, plots


def main() -> None:
    d = data.build(write=False)
    panel, terms = d["panel"], d["terms"]
    shapes, leftovers = model.all_shapes(panel)
    all_match = model.match(shapes, terms)
    brands = C.BRANDS

    plots.fig_how_it_works(C.FIGURES / "1_how_it_works.png")
    plots.fig_group_shapes(
        shapes, terms,
        ["fitness_drink", "fitness_ritual", "mainstream_energy",
         "everyday_caffeine", "sports_hydration"],
        C.FIGURES / "2_the_shapes.png")
    plots.fig_which_group(
        all_match, model.match_across_years(leftovers, shapes, terms, brands),
        model.match_across_windows(panel, terms, brands), brands,
        C.FIGURES / "3_the_brands.png")
    plots.fig_all_terms(
        all_match.loc[[t for t in all_match.index
                       if terms["group"].get(t) != "reference"]],
        terms, C.FIGURES / "4_every_term.png")
    print("figures written to", C.FIGURES)


if __name__ == "__main__":
    main()

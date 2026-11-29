"""Build the analysis panel: views per day, traffic adjustment, inclusion filter."""
import _setup  # noqa: F401

from bev_seasonality import config as C
from bev_seasonality import panel


def main() -> None:
    d = panel.build(write=True)
    q = d["quality"]
    lines = ["ARTICLE QUALITY AND INCLUSION", "=" * 78, "",
             f"sample {C.SAMPLE_START} to {C.SAMPLE_END}  "
             f"({len(d['vpd'])} months, {d['vpd'].shape[1]} articles)",
             f"inclusion filter: n_months >= {C.MIN_MONTHS} "
             f"and median views/day >= {C.MIN_MEDIAN_VPD}",
             f"short-sample tier (reported separately): "
             f"n_months >= {C.MIN_MONTHS_SHORT}", ""]
    lines.append(q.rename_axis("article").reset_index().sort_values(["group", "article"]).set_index("article").to_string())
    lines += ["", f"included: {len(d['included'])}",
              f"excluded: {d['excluded']}", "",
              "COMMON TRAFFIC INDEX (cross-sectional median of article-relative traffic)",
              "-" * 78,
              f"first month {d['traffic_index'].iloc[0]:.3f}, "
              f"last month {d['traffic_index'].iloc[-1]:.3f}, "
              f"change {(d['traffic_index'].iloc[-1] / d['traffic_index'].iloc[0] - 1) * 100:+.1f}%"]
    (C.RESULTS / "panel_quality.txt").write_text("\n".join(lines))
    print("\n".join(lines[-6:]))


if __name__ == "__main__":
    main()

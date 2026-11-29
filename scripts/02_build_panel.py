"""Build the analysis panel: load the Trends series, trim and filter."""
import _setup  # noqa: F401

from bev_seasonality import config as C
from bev_seasonality import trends as T


def main() -> None:
    d = T.build(write=True)
    lines = ["TERM QUALITY AND INCLUSION", "=" * 78, "",
             f"sample {C.SAMPLE_START} to {C.SAMPLE_END}, geo {C.GEO} "
             f"({len(d['raw'])} months, {d['raw'].shape[1]} terms)",
             "",
             "A Trends value is a share of searches within its own month, so no",
             "days-in-month correction and no platform traffic index are applied.",
             "Each series is rescaled to 100 at its own maximum and rounded, so a",
             f"series starts at the first month after which a 7-month rolling",
             f"median stays above {C.MIN_LEVEL:.0f}; at least {C.MIN_MONTHS} months must remain.",
             "Reference and entity-check terms are exempt from the level trim: they",
             "are spiky or deliberately contaminated by construction.",
             "",
             d["quality"].rename_axis("term").reset_index()
                 .sort_values(["group", "term"]).set_index("term").to_string(),
             "",
             f"included: {len(d['included'])} of {d['raw'].shape[1]}",
             f"dropped:  {d['dropped']}",
             "",
             "SHARED-PEAK DIAGNOSTIC", "-" * 78,
             "A Trends value is a share of searches, so unrelated terms should not",
             "reach their all-time maximum in the same month. Count by month:",
             "",
             T.shared_peak_months(d["raw"]).head(5).to_string()]
    (C.RESULTS / "panel_quality.txt").write_text("\n".join(lines))
    print("\n".join(lines[-8:]))


if __name__ == "__main__":
    main()

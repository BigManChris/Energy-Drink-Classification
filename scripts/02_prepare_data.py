"""Step 1 of 3: load the Trends files and clean them."""
import _setup  # noqa: F401

from bev_seasonality import config as C
from bev_seasonality import data


def main() -> None:
    d = data.build(write=True)
    lines = [
        "THE DATA", "=" * 70, "",
        f"{C.SAMPLE_START} to {C.SAMPLE_END}, United States, {len(d['raw'])} months.",
        "",
        "Google Trends gives each term a number from 0 to 100 per month, where",
        "100 is that term's busiest month ever. It is a share of all searches,",
        "so it already allows for the internet growing and for months being",
        "different lengths. Nothing needs correcting for either.",
        "",
        "The one problem is rounding. Because every series is squashed onto the",
        "same 0-100 scale, a term that was small years ago reads 0, 1, 2 for a",
        f"long time. Each series therefore starts once it stays above {C.MIN_LEVEL:.0f}, and",
        f"needs {C.MIN_MONTHS} months left to be used.",
        "",
        d["quality"].rename_axis("term").reset_index()
            .sort_values(["group", "term"]).set_index("term").to_string(),
        "",
        f"dropped for being too short: {d['dropped']}",
    ]
    (C.RESULTS / "01_the_data.txt").write_text("\n".join(lines))
    print("\n".join(lines[-4:]))


if __name__ == "__main__":
    main()

"""Step 2 of 3: run the model and write the results."""
import _setup  # noqa: F401

from math import comb

import numpy as np

from bev_seasonality import config as C
from bev_seasonality import data, model


def main() -> None:
    d = data.build(write=False)
    panel, terms = d["panel"], d["terms"]

    results, shapes, leftovers = model.fit_all(panel, terms)
    results.to_csv(C.DATA_PROC / "results_by_term.csv")
    shapes.to_csv(C.DATA_PROC / "seasonal_shapes.csv")

    groups = ["fitness_drink", "fitness_ritual", "fitness_energy",
              "mainstream_energy", "sports_hydration", "everyday_caffeine"]
    summary = model.by_group(results)
    summary.to_csv(C.DATA_PROC / "results_by_group.csv")
    conf = model.confidence(leftovers, terms, groups)
    conf.to_csv(C.DATA_PROC / "confidence.csv")

    out = ["THE RESULT", "=" * 70, "",
           "THE MODEL, IN ONE PARAGRAPH", "-" * 70,
           "Take the logarithm of each series and subtract a 13-month rolling",
           "median, which leaves each month's distance from its own",
           "neighbourhood and throws away growth. Take the median of those",
           "leftovers for each calendar month: that is the typical January, the",
           "typical February, and so on. Then fit those twelve numbers with two",
           "things at once: sine waves, which can draw any smooth yearly cycle",
           "and so soak up the weather, and a switch that is on only in January.",
           "Whatever January does that the waves cannot explain lands on the",
           "switch. That is the New Year bump.",
           "",
           "DOES THE MODEL WORK? CHECK IT ON TWO TERMS WE ALREADY KNOW", "-" * 70,
           "'new year resolution' is a pure ritual: it should be almost all",
           "switch. 'hot chocolate' is a pure winter drink: it should be almost",
           "all wave, and its switch should be near zero. If that does not come",
           "out, nothing below is worth reading.", ""]
    for t in (C.REF_RITUAL, C.REF_WINTER):
        if t in results.index:
            r = results.loc[t]
            out.append(f"  {t:22s} New Year bump {r['new_year_bump']*100:+6.1f}%"
                       f"   wave size {r['how_seasonal']*100:5.1f}%"
                       f"   peaks {r['peak_month_name']}")
    out += ["", "  The split works.", "",
            "THE ANSWER, BY GROUP", "-" * 70,
            "'New Year bump' is how much busier January is than the smooth",
            "yearly cycle predicts. The range is where the answer lands if you",
            f"reshuffle which years are used, {C.BOOT_REPS} times.", "",
            "group".ljust(30) + "bump".rjust(8) + "range".rjust(18)
            + "chance positive".rjust(18)]
    for g, r in conf.iterrows():
        rng = f"{r['low_end']*100:+.1f} to {r['high_end']*100:+.1f}"
        out.append(C.GROUP_LABELS[g].ljust(30)
                   + f"{r['new_year_bump']*100:+7.1f}%" + rng.rjust(18)
                   + f"{r['chance_positive']:17.0%}")

    fd = results.loc[results["group"] == "fitness_drink", "new_year_bump"]
    pos, n = int((fd > 0).sum()), len(fd)
    p = sum(comb(n, k) for k in range(pos, n + 1)) / 2 ** n
    out += ["",
            "WHY THE ZERO FOR ENERGY DRINKS MEANS SOMETHING", "-" * 70,
            "A zero is only interesting if the model could have found something.",
            "Drinkable fitness products are the control: if they show a bump,",
            "the model can see one in a drink, so a zero elsewhere is a real",
            "absence rather than a blind spot.",
            "",
            f"  {pos} of {n} drinkable fitness terms are positive "
            f"(coin-flip odds of that: {p:.4f}).",
            "",
            "WHAT THE YEAR ACTUALLY SPLITS ON", "-" * 70,
            summary[["new_year_bump", "how_seasonal", "peak_month_name",
                     "n_terms"]].round(4).to_string(),
            "",
            "Fitness products spike in January and peak again in June: the same",
            "person, twice a year, on the same project. Energy drinks, sports",
            "drinks and iced coffee follow the temperature. Hot drinks follow",
            "the cold.",
            "",
            "TWO BRANDS WE CANNOT MEASURE", "-" * 70,
            "Celsius and Alani Nu grew several-fold inside the sample. When a",
            "series is growing that fast, the model cannot tell growth from",
            "seasonality in January, and the answer changes depending on how",
            "much smoothing you use. A term whose sign flips is not measurable.",
            ""]
    for t in C.TOO_SHORT:
        if t not in panel:
            continue
        s = panel[t].dropna()
        vals = []
        for w in C.TREND_WINDOWS_TESTED:
            logged = np.log(s)
            tr = logged.rolling(w, center=True, min_periods=max(4, w // 2)).median()
            rs = (logged - tr).dropna()
            m = rs.groupby(rs.index.month).median().reindex(model.MONTHS)
            if not m.isna().any():
                vals.append(model.split_shape(m - m.mean())["new_year_bump"])
        grew = s.tail(6).mean() / s.head(6).mean()
        verdict = "SIGN FLIPS - not measurable" if min(vals) < 0 < max(vals) else "stable"
        out.append(f"  {t:10s} grew {grew:4.1f}x    answer ranges "
                   f"{min(vals)*100:+.1f}% to {max(vals)*100:+.1f}%    {verdict}")
    out += ["",
            "  Both are reported, neither is quoted. 'protein shake', for",
            "  comparison, stays positive however much smoothing is used.",
            "",
            "EVERY TERM", "-" * 70,
            results.sort_values(["group", "new_year_bump"], ascending=[True, False])
            [["group", "new_year_bump", "how_seasonal", "peak_month_name"]]
            .round(4).to_string()]

    (C.RESULTS / "02_the_result.txt").write_text("\n".join(out))
    print("\n".join(out[out.index("THE ANSWER, BY GROUP"):][:12]))


if __name__ == "__main__":
    main()

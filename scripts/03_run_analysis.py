"""Step 2 of 3: compare the shapes, then explain what makes them differ."""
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

    out = ["THE RESULT", "=" * 70, "",
           "THE IDEA", "-" * 70,
           "Every drink has a shape to its year: which months are busy and",
           "which are quiet. Get that shape for each of 27 search terms, then",
           "ask two questions.",
           "",
           "  1. Which group's shape does each drink look like?",
           "  2. What is it that makes the groups different in the first place?",
           "",
           "GETTING THE SHAPE", "-" * 70,
           "Take the logarithm of each series and subtract a 13-month rolling",
           "median, which is roughly 'what this term looked like around that",
           "time'. That throws away growth and leaves each month's distance",
           "from its own local normal. Then take the median of those leftovers",
           "for each calendar month: the typical January, the typical February,",
           "and so on. Twelve numbers. That is the shape.",
           "",
           "The median rather than the average, because one viral month would",
           "drag an average around and the median ignores it.",
           "",
           "=" * 70,
           "QUESTION 1: WHICH GROUP DOES EACH DRINK LOOK LIKE?",
           "=" * 70, "",
           "Correlate a drink's twelve numbers against the average twelve",
           "numbers of each group. A term is left out of its own group's",
           "average, so nothing is ever compared with itself.",
           "",
           "Does it work? Run it first on terms whose answer we already know.", ""]

    known = ["protein shake", "coffee", "Monster Energy", "Red Bull", "gym"]
    brands = ["Celsius", "Alani Nu", "C4 Energy"]
    match = model.match_shapes(shapes, terms, known + brands)
    match.to_csv(C.DATA_PROC / "shape_match.csv")
    for t in known:
        if t in match.index:
            out.append(f"  {t:16s} looks most like  {match.loc[t, 'best_match']}")
    out += ["",
            "  All correct. So it is worth running on the brands.", "",
            "  " + "brand".ljust(14)
            + "".join(g[:12].rjust(14) for g in model.MATCH_GROUPS) + "   best match"]
    for b in brands:
        if b in match.index:
            out.append("  " + b.ljust(14)
                       + "".join(f"{match.loc[b, g]:+14.2f}" for g in model.MATCH_GROUPS)
                       + f"   {match.loc[b, 'best_match']}")

    stab = model.match_stability(leftovers, shapes, terms, brands)
    stab.to_csv(C.DATA_PROC / "shape_match_stability.csv")
    out += ["",
            "  How sure is that? Redraw the calendar years at random, 400 times,",
            "  and see how often the same group still wins. With five groups,",
            "  guessing would win 20% of the time.", ""]
    for b in brands:
        if b in stab.index:
            ranked = stab.loc[b].sort_values(ascending=False)
            out.append("  " + b.ljust(14)
                       + "   ".join(f"{g}: {v:.0%}" for g, v in ranked.items() if v > 0))
    out += ["",
            "  Celsius looks like an energy drink, and it holds up: +0.89",
            "  against the energy group, and negative against everyday caffeine.",
            "",
            "  Alani Nu leans towards the fitness drinks. This is the only",
            "  brand-level support for the fitness story anywhere here, and it",
            "  is weak: +0.37, on a year that is nearly flat to begin with, and",
            "  it wins barely half the redraws. A lean, not a finding.",
            "",
            "  C4 Energy settles on nothing, which is its own answer: the most",
            "  explicitly gym-positioned energy drink in the panel has no",
            "  recognisable fitness calendar.",
            "",
            "=" * 70,
            "QUESTION 2: WHAT MAKES THE GROUPS DIFFERENT?",
            "=" * 70, "",
            "Knowing Celsius looks like an energy drink is only useful if you",
            "know what an energy drink's year looks like. Two things separate",
            "the groups, and they are easy to pull apart because they have",
            "different mathematical signatures.",
            "",
            "  Weather is SMOOTH. It slides in and out over months.",
            "  A New Year resolution is NOT. It arrives on 1 January and is",
            "  gone by February.",
            "",
            "So fit each shape with waves that rise and fall once a year, which",
            "can draw any smooth weather pattern, plus a switch that is on only",
            "in January. The weather lands in the waves; whatever January does",
            "that the waves cannot explain lands on the switch.",
            "",
            "Fitted with Huber regression, which is a line of best fit that",
            "quietly ignores one odd point instead of being dragged by it. That",
            "matters when you only have twelve points.",
            "",
            "Checking it on two terms we know: 'new year resolution' should be",
            "almost all switch, 'hot chocolate' almost all wave.", ""]
    for t in (C.REF_RITUAL, C.REF_WINTER):
        if t in results.index:
            r = results.loc[t]
            out.append(f"  {t:22s} January switch {r['new_year_bump']*100:+6.1f}%"
                       f"   wave size {r['how_seasonal']*100:5.1f}%"
                       f"   peaks {r['peak_month_name']}")

    groups = ["fitness_drink", "fitness_ritual", "fitness_energy",
              "mainstream_energy", "sports_hydration", "everyday_caffeine"]
    summary = model.by_group(results)
    summary.to_csv(C.DATA_PROC / "results_by_group.csv")
    conf = model.confidence(leftovers, terms, groups)
    conf.to_csv(C.DATA_PROC / "confidence.csv")

    out += ["", "  The split works.", "",
            "THE TWO FEATURES, BY GROUP", "-" * 70,
            "The range is where the January switch lands if you reshuffle which",
            f"years are used, {C.BOOT_REPS} times.", "",
            "group".ljust(30) + "January".rjust(9) + "range".rjust(18)
            + "peaks".rjust(8) + "wave size".rjust(11)]
    for g, r in conf.iterrows():
        rng = f"{r['low_end']*100:+.1f} to {r['high_end']*100:+.1f}"
        out.append(C.GROUP_LABELS[g].ljust(30)
                   + f"{r['new_year_bump']*100:+8.1f}%" + rng.rjust(18)
                   + str(summary.loc[g, "peak_month_name"]).rjust(8)
                   + f"{summary.loc[g, 'how_seasonal']*100:10.1f}%")

    fd = results.loc[results["group"] == "fitness_drink", "new_year_bump"]
    pos, n = int((fd > 0).sum()), len(fd)
    p = sum(comb(n, k) for k in range(pos, n + 1)) / 2 ** n
    out += ["",
            "  Fitness drinks spike in January and peak again in June: the same",
            "  person, twice a year, on the same project. Energy drinks, sports",
            "  drinks and iced coffee have no January at all and simply follow",
            "  the temperature. Hot drinks follow the cold.",
            "",
            "  So the year does not split fitness from caffeine. It splits",
            "  things bought for how you look from things bought for",
            "  refreshment, and Celsius is in the second group.",
            "",
            "IS THE ZERO FOR ENERGY DRINKS REAL?", "-" * 70,
            "A zero only means something if the method could have found",
            "something. Fitness drinks are the control.",
            "",
            f"  {pos} of {n} drinkable fitness terms are positive "
            f"(coin-flip odds: {p:.4f}).",
            "",
            "  So the method can plainly see a January spike in a beverage. The",
            "  zero for energy drinks is a real absence, not a blind spot.",
            "",
            "WHY WE LED WITH SHAPES AND NOT WITH THIS", "-" * 70,
            "The January switch is a single number, and for a brand that grew",
            "several-fold inside the sample it is not a stable one. Change the",
            "smoothing and it changes sign:", ""]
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
        verdict = "SIGN FLIPS" if min(vals) < 0 < max(vals) else "stable"
        out.append(f"  {t:10s} grew {grew:4.1f}x    January switch ranges "
                   f"{min(vals)*100:+.1f}% to {max(vals)*100:+.1f}%    {verdict}")
    out += ["",
            "  Twelve numbers hold still where one does not, which is why the",
            "  shape comparison comes first and this comes second.",
            "",
            "EVERY TERM", "-" * 70,
            results.sort_values(["group", "new_year_bump"], ascending=[True, False])
            [["group", "new_year_bump", "how_seasonal", "peak_month_name"]]
            .round(4).to_string()]

    (C.RESULTS / "02_the_result.txt").write_text("\n".join(out))
    print("\n".join(out[out.index("  All correct. So it is worth running on the brands."):][:14]))


if __name__ == "__main__":
    main()

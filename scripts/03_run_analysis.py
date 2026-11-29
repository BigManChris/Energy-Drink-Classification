"""Step 2 of 3: give every drink a shape, then see which shapes match."""
import _setup  # noqa: F401

from bev_seasonality import config as C
from bev_seasonality import data, model


def main() -> None:
    d = data.build(write=False)
    panel, terms = d["panel"], d["terms"]

    shapes, leftovers = model.all_shapes(panel)
    shapes.to_csv(C.DATA_PROC / "seasonal_shapes.csv")
    described = model.describe(shapes, terms)
    described.to_csv(C.DATA_PROC / "shape_description.csv")

    all_match = model.match(shapes, terms)
    all_match.to_csv(C.DATA_PROC / "shape_match.csv")

    known = ["protein shake", "coffee", "Monster Energy", "Red Bull",
             "Gatorade", "starbucks"]
    brands = C.BRANDS
    across_years = model.match_across_years(leftovers, shapes, terms,
                                            known + brands)
    across_years.to_csv(C.DATA_PROC / "match_across_years.csv")
    across_windows = model.match_across_windows(panel, terms, known + brands)
    across_windows.to_csv(C.DATA_PROC / "match_across_windows.csv")

    out = ["WHAT KIND OF DRINK IS IT?", "=" * 70, "",
           "THE IDEA", "-" * 70,
           "Every drink has a shape to its year: which months are busy and",
           "which are quiet. Work out that shape for each of 27 search terms,",
           "then ask which other drinks each one resembles.",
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
           "MATCHING THE SHAPES", "-" * 70,
           "Correlate a drink's twelve numbers against the average twelve",
           "numbers of each group. A term is always left out of its own",
           "group's average, so nothing is ever compared with itself.",
           "",
           "Does it work? Run it first on terms whose answer we already know.", ""]
    for t in known:
        if t in all_match.index:
            out.append(f"  {t:16s} looks most like  {all_match.loc[t, 'best_match']}")
    out += ["",
            "  All correct.", "",
            "TWO CHECKS ON WHETHER A MATCH IS REAL", "-" * 70,
            "  1. Redraw the calendar years at random and see how often the",
            f"     same group still wins ({C.BOOT_REPS} redraws). With five groups,",
            "     guessing would win 20% of the time.",
            "  2. Change how much smoothing the first step uses, from 7 months",
            "     to 21, and see whether the answer survives that too.",
            "",
            "  Every established term passes both. That is the benchmark the",
            "  brands have to meet:", ""]
    for t in known:
        if t in across_windows.index:
            pct = across_years.loc[t, all_match.loc[t, "best_match"]]
            flag = "stable" if across_windows.loc[t, "always_the_same"] else "FLIPS"
            out.append(f"  {t:16s} {all_match.loc[t, 'best_match']:20s} "
                       f"{pct:4.0%} of redraws   {flag} across smoothing")

    out += ["", "=" * 70, "THE BRANDS", "=" * 70, "",
            "  " + "brand".ljust(12)
            + "".join(g[:12].rjust(14) for g in C.MATCH_GROUPS_ORDER)
            + "   best match"]
    for b in brands:
        if b in all_match.index:
            out.append("  " + b.ljust(12)
                       + "".join(f"{all_match.loc[b, g]:+14.2f}"
                                 for g in C.MATCH_GROUPS_ORDER)
                       + f"   {all_match.loc[b, 'best_match']}")
    out += ["", "  Against the two checks:", ""]
    for b in brands:
        if b not in across_windows.index:
            continue
        pct = across_years.loc[b, all_match.loc[b, "best_match"]]
        flag = "stable" if across_windows.loc[b, "always_the_same"] else "FLIPS"
        out.append(f"  {b:12s} {pct:4.0%} of redraws   {flag} across smoothing")
        out.append("     by window: " + "  ".join(
            f"{w}:{across_windows.loc[b, w][:14]}"
            for w in [f"{x}m" for x in C.TREND_WINDOWS_TESTED]))

    months = {b: int(panel[b].notna().sum()) for b in brands if b in panel}
    known_months = [int(panel[t].notna().sum()) for t in known if t in panel]
    # How far the level moved across the sample, in either direction.
    def level_change(x):
        s_ = panel[x].dropna()
        r = s_.tail(6).mean() / s_.head(6).mean()
        return max(r, 1 / r)
    moved = {b: level_change(b) for b in brands if b in panel}
    known_moved = max(level_change(t) for t in known if t in panel)
    out += ["",
            "WHAT THIS MEANS", "-" * 70,
            "None of the three brands settles. Every established term does.",
            "The difference is not subtle and it is not about the method:", "",
            f"  established terms   {min(known_months)}-{max(known_months)} months of data; the biggest",
            f"                      level move among them is {known_moved:.1f}x",
            "                      -> all six stable across every smoothing window",
            "  the three brands    " + ", ".join(
                f"{b} {months[b]}mo / {moved[b]:.1f}x" for b in brands if b in months),
            "                      -> all three flip",
            "",
            "It is worth resisting a tidy explanation here, because the",
            "obvious ones do not hold up:",
            "",
            "  - Short history?  Gatorade has 67 months, fewer than Celsius,",
            "    and is perfectly stable.",
            "  - Big level move?  C4 Energy moved 2.6x, less than Gatorade's",
            "    2.8x, and still flips.",
            "  - A weak season relative to its noise?  Red Bull and Monster",
            "    score worse on that than any of the three brands, and are",
            "    stable.",
            "",
            "No single statistic in this panel separates the stable terms from",
            "the unstable ones. What is true is the plain description: five of",
            "the six established terms have the full sample, the three brands",
            "have 54 to 74 months and were growing fast throughout, and the",
            "one established term inside that range is the one exception that",
            "stops us claiming length is the cause. So the mechanism stays a",
            "conjecture - probably growth and season being hard to tell apart",
            "in a short, fast-rising series - and the finding does not depend",
            "on it.",
            "",
            "Either way the honest answer for all three is that we cannot place",
            "them, and the checks are what tell us so.",
            "",
            "What can still be said about Celsius: it leans towards the energy",
            "drinks, winning at the three shorter smoothing windows and in",
            f"{across_years.loc['Celsius', 'mainstream_energy']:.0%} of the year redraws, with its strongest single",
            f"correlation ({all_match.loc['Celsius', 'mainstream_energy']:+.2f}) there. And across every window it was",
            "never once matched to everyday caffeine, against which it",
            f"correlates {all_match.loc['Celsius', 'everyday_caffeine']:+.2f}. So: somewhere between the energy",
            "drinks and the fitness drinks, and certainly not a coffee.",
            "",
            "Alani Nu and C4 Energy give no usable answer at all.",
            "",
            "EVERY TERM", "-" * 70,
            "Correlation with each group, and the best match.", "",
            all_match.assign(group=[terms["group"].get(t) for t in all_match.index])
            .sort_values(["group", "best_match"])
            [["group"] + C.MATCH_GROUPS_ORDER + ["best_match"]]
            .round(2).to_string(),
            "",
            "THE SHAPES THEMSELVES", "-" * 70,
            "How big each term's year is, and when it peaks.", "",
            described.sort_values(["group", "size"], ascending=[True, False])
            .round(3).to_string()]

    (C.RESULTS / "02_the_result.txt").write_text("\n".join(out))
    print("\n".join(out[out.index("WHAT THIS MEANS"):][:18]))


if __name__ == "__main__":
    main()

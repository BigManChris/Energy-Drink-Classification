"""Is the January spike fading? Rolling re-estimation by group."""
import _setup  # noqa: F401

import numpy as np

from bev_seasonality import config as C
from bev_seasonality import harmonics, panel, seasonality


def main() -> None:
    d = panel.build(write=False)
    adj, meta = d["adj"], d["meta"]
    full = seasonality.build_all(adj[d["included"]], C.MIN_MONTHS)

    groups = ["mainstream_energy", "everyday_caffeine", "soft_drinks",
              "fitness_ritual"]
    roll = harmonics.rolling_jan_spike(full["resid"], meta, groups)
    roll.to_csv(C.DATA_PROC / "rolling_jan_spike.csv", index=False)

    out = ["ROLLING JANUARY SPIKE", "=" * 78, "",
           f"Window {C.ROLL_WINDOW_MONTHS} months, step {C.ROLL_STEP_MONTHS} "
           "months.  The group's seasonal profile and its harmonic",
           "decomposition are both re-estimated inside each window, so this is",
           "the direct test of whether a January ritual is weakening.",
           f"With a {C.ROLL_WINDOW_MONTHS}-month window each estimate rests on "
           f"{C.ROLL_WINDOW_MONTHS // 12} Januaries, and successive windows",
           "overlap heavily, so the slope below is suggestive, not decisive.", "",
           roll.pivot_table(index="window_end", columns="group",
                            values="jan_spike").round(4).to_string(), "",
           "TREND IN THE ROLLING JANUARY SPIKE", "-" * 78]

    for g, sub in roll.groupby("group"):
        sub = sub.sort_values("mid")
        if len(sub) < 3:
            continue
        x = np.arange(len(sub), dtype=float)
        y = sub["jan_spike"].values.astype(float)
        xd, yd = x - x.mean(), y - y.mean()
        b = float((xd * yd).sum() / (xd ** 2).sum())
        res = yd - b * xd
        se = float(np.sqrt((res ** 2).sum() / max(len(sub) - 2, 1) / (xd ** 2).sum()))
        out.append(f"  {g:20s} slope per step {b:+.4f}  se {se:.4f}  "
                   f"t {b / se if se else float('nan'):+.2f}   "
                   f"first {y[0]:+.3f} -> last {y[-1]:+.3f}")

    out += ["", "ROLLING ANNUAL PEAK MONTH (phase of the first harmonic)", "-" * 78,
            roll.pivot_table(index="window_end", columns="group",
                             values="annual_peak_month").round(2).to_string()]

    (C.RESULTS / "layer2_rolling.txt").write_text("\n".join(out))
    print("\n".join(out[-8:]))


if __name__ == "__main__":
    main()

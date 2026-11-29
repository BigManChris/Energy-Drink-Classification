"""Is the January ritual fading? Rolling re-estimation by group."""
import _setup  # noqa: F401

import numpy as np

from bev_seasonality import config as C
from bev_seasonality import harmonics, seasonality, trends as T


def main() -> None:
    d = T.build(write=False)
    full = seasonality.build_all(d["panel"], C.MIN_MONTHS)
    groups = ["fitness_drink", "fitness_ritual", "mainstream_energy",
              "everyday_caffeine", "sports_hydration"]
    roll = harmonics.rolling_jan_spike(full["resid"], d["meta"], groups)
    roll.to_csv(C.DATA_PROC / "rolling_jan_spike.csv", index=False)

    out = ["ROLLING JANUARY SPIKE", "=" * 78, "",
           f"Window {C.ROLL_WINDOW_MONTHS} months, step {C.ROLL_STEP_MONTHS}. Both the profile and its",
           "decomposition are re-estimated inside each window.",
           f"Each estimate rests on {C.ROLL_WINDOW_MONTHS // 12} Januaries and successive windows share",
           f"{C.ROLL_WINDOW_MONTHS - C.ROLL_STEP_MONTHS} months, so the slope below is suggestive and its",
           "t-statistic is decoration.", "",
           roll.pivot_table(index="window_end", columns="group",
                            values="jan_spike").round(4).to_string(), "",
           "TREND IN THE ROLLING SPIKE", "-" * 78]
    for g, sub in roll.groupby("group"):
        sub = sub.sort_values("mid")
        if len(sub) < 3:
            continue
        x = np.arange(len(sub), dtype=float)
        y = sub["jan_spike"].values.astype(float)
        xd, yd = x - x.mean(), y - y.mean()
        b = float((xd * yd).sum() / (xd ** 2).sum())
        r = yd - b * xd
        se = float(np.sqrt((r ** 2).sum() / max(len(sub) - 2, 1) / (xd ** 2).sum()))
        out.append(f"  {g:20s} slope per step {b:+.4f}  se {se:.4f}  "
                   f"first {y[0]:+.3f} -> last {y[-1]:+.3f}")
    (C.RESULTS / "rolling.txt").write_text("\n".join(out))
    print("\n".join(out[-7:]))


if __name__ == "__main__":
    main()

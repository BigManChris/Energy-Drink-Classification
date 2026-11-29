"""Every figure in the report.

Conventions, applied to all figures: thin marks, recessive grid and axes, a
legend whenever more than one series is drawn, direct labels where they fit, and
a categorical palette assigned in fixed slot order (see config.GROUP_COLORS).
The scatter uses marker shape as well as colour, because colour alone cannot
separate six categories for a colour-blind reader.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config as C

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "font.size": 9,
    "font.family": "DejaVu Sans",
    "axes.edgecolor": C.GRID,
    "axes.labelcolor": C.INK,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.titlecolor": C.INK,
    "axes.grid": True,
    "grid.color": C.GRID,
    "grid.linewidth": 0.6,
    "grid.alpha": 0.9,
    "xtick.color": C.INK_SOFT,
    "ytick.color": C.INK_SOFT,
    "legend.frameon": False,
    "legend.fontsize": 8,
})



def _repel(ax, xs, ys, texts, fontsize=6.8, iters=120, dy=0.9):
    """Place point labels and push overlapping ones apart vertically.

    matplotlib has no label-repulsion, and a scatter of thirty beverages puts
    half of them in one cluster, so this does a few passes of bounding-box
    separation in display coordinates.
    """
    fig = ax.figure
    fig.canvas.draw()
    arts = []
    for x, y, t in zip(xs, ys, texts):
        arts.append(ax.annotate(t, xy=(x, y), xytext=(5, 3),
                                textcoords="offset points", fontsize=fontsize,
                                color=C.INK_SOFT, zorder=4))
    rend = fig.canvas.get_renderer()
    for _ in range(iters):
        boxes = [a.get_window_extent(renderer=rend) for a in arts]
        moved = False
        for i in range(len(arts)):
            for j in range(i + 1, len(arts)):
                if not boxes[i].overlaps(boxes[j]):
                    continue
                moved = True
                hi, lo = (i, j) if boxes[i].y0 >= boxes[j].y0 else (j, i)
                for k, sign in ((hi, +1), (lo, -1)):
                    ox, oy = arts[k].get_position()
                    arts[k].set_position((ox, oy + sign * dy))
                boxes[hi] = arts[hi].get_window_extent(renderer=rend)
                boxes[lo] = arts[lo].get_window_extent(renderer=rend)
        if not moved:
            break
    return arts

def _tidy(ax, ylabel=None, title=None, xlabel=None):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_axisbelow(True)
    if ylabel:
        ax.set_ylabel(ylabel, color=C.INK_SOFT)
    if xlabel:
        ax.set_xlabel(xlabel, color=C.INK_SOFT)
    if title:
        ax.set_title(title, loc="left", pad=10)
    return ax


# ---------------------------------------------------------------- figure 1
def fig_traffic_index(idx: pd.Series, path):
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    ax.plot(idx.index.to_timestamp(), idx.values, lw=2, color=C.GROUP_COLORS["reference"])
    ax.axhline(1.0, lw=0.8, color=C.INK_SOFT, ls=(0, (4, 3)))
    _tidy(ax, ylabel="index (sample median = 1)",
          title="English Wikipedia traffic fell by about half over the sample")
    ax.annotate("every raw January/Q4 ratio inherits this drift",
                xy=(idx.index[-18].to_timestamp(), idx.iloc[-18]),
                xytext=(-10, 28), textcoords="offset points",
                fontsize=8, color=C.INK_SOFT,
                arrowprops=dict(arrowstyle="-", lw=0.8, color=C.INK_SOFT))
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 2
def fig_example_series(adj: pd.DataFrame, articles: list[str], path):
    fig, axes = plt.subplots(len(articles), 1, figsize=(7.2, 1.5 * len(articles)),
                             sharex=True)
    for ax, article in zip(np.atleast_1d(axes), articles):
        s = adj[article].dropna()
        ax.plot(s.index.to_timestamp(), s.values, lw=1.6, color=C.INK)
        jan = s[s.index.month == 1]
        ax.plot(jan.index.to_timestamp(), jan.values, "o", ms=4.5,
                color=C.GROUP_COLORS["fitness_ritual"], zorder=3,
                markeredgecolor="white", markeredgewidth=0.8)
        _tidy(ax, ylabel="views/day")
        ax.text(0.005, 0.93, article, transform=ax.transAxes, va="top",
                fontsize=9, fontweight="bold", color=C.INK)
    np.atleast_1d(axes)[0].set_title(
        "Traffic-adjusted attention, with Januaries marked", loc="left", pad=10)
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 3
def fig_lift_by_group(summary: pd.DataFrame, path):
    d = summary.copy()
    labels = [C.GROUP_LABELS[g] for g in d.index]
    vals = (np.exp(d["mean_log_lift"]) - 1) * 100
    err = d["se_clustered"].values * 100
    colors = [C.GROUP_COLORS[g] for g in d.index]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    y = np.arange(len(d))[::-1]
    ax.barh(y, vals, height=0.62, color=colors,
            error_kw=dict(lw=1.0, ecolor=C.INK_SOFT, capsize=2.5),
            xerr=np.nan_to_num(err, nan=0.0))
    ax.axvline(0, lw=0.9, color=C.INK)
    span = float(np.nanmax(np.abs(vals))) + float(np.nanmax(np.nan_to_num(err)))
    pad = 0.06 * span
    for yi, v, e in zip(y, vals, np.nan_to_num(err)):
        off = (v + e + pad) if v >= 0 else (v - e - pad)
        ax.text(off, yi, f"{v:+.0f}%", va="center",
                ha="left" if v >= 0 else "right",
                fontsize=8.5, color=C.INK, fontweight="bold")
    ax.set_xlim(-span * 1.35, span * 1.35)
    ax.set_yticks(y, labels, color=C.INK)
    ax.xaxis.grid(True); ax.yaxis.grid(False)
    _tidy(ax, xlabel="January versus the preceding Oct-Dec, %, traffic-adjusted",
          title="A January lift exists for fitness, not for drinking caffeine")
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 4
def fig_seasonal_profiles(profiles: pd.DataFrame, meta: pd.DataFrame,
                          groups: list[str], path):
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    x = np.arange(1, 13)
    for g in groups:
        cols = [a for a in profiles.columns if meta["group"].get(a) == g]
        if not cols:
            continue
        prof = profiles[cols].mean(axis=1).reindex(x)
        ax.plot(x, prof.values * 100, lw=2, color=C.GROUP_COLORS[g],
                marker="o", ms=4, markeredgecolor="white", markeredgewidth=0.7,
                label=C.GROUP_LABELS[g])
        ax.annotate(C.GROUP_LABELS[g].split(" (")[0], xy=(12, prof.loc[12] * 100),
                    xytext=(6, 0), textcoords="offset points", va="center",
                    fontsize=7.5, color=C.GROUP_COLORS[g], fontweight="bold")
    ax.axhline(0, lw=0.9, color=C.INK)
    ax.set_xticks(x, C.MONTH_NAMES)
    ax.set_xlim(0.6, 15.6)
    ax.legend(loc="upper right", ncols=1)
    _tidy(ax, ylabel="seasonal index, log points x100",
          title="Group-average seasonal shape, trend removed")
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 5
def fig_seasonal_map(fits, path):
    """Thermal orientation against the January ritual term."""
    fig, ax = plt.subplots(figsize=(7.6, 5.6))
    for g, sub in fits.groupby("group"):
        ax.scatter(sub["summer_score"] * 100, sub["jan_spike"] * 100,
                   s=48, color=C.GROUP_COLORS[g], marker=C.GROUP_MARKERS[g],
                   edgecolor="white", linewidth=0.8, zorder=3,
                   label=C.GROUP_LABELS[g])
    ax.axhline(0, lw=0.9, color=C.INK)
    ax.axvline(0, lw=0.9, color=C.INK)
    _tidy(ax,
          xlabel="thermal orientation: annual cycle projected on a July peak (log pts x100)",
          ylabel="January-specific spike (log pts x100)",
          title="Fitness goods carry a January term; drinks do not")
    ax.legend(loc="lower right", fontsize=7.5)
    ax.margins(x=0.12, y=0.10)
    _repel(ax, fits["summer_score"] * 100, fits["jan_spike"] * 100, fits.index)
    ax.text(0.99, 0.985, "peaks in summer \u2192", transform=ax.transAxes,
            ha="right", va="top", fontsize=7.5, color=C.INK_SOFT, style="italic")
    ax.text(0.01, 0.985, "\u2190 peaks in winter", transform=ax.transAxes,
            ha="left", va="top", fontsize=7.5, color=C.INK_SOFT, style="italic")
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 5b
def fig_jan_spike_bars(fits, path):
    d = fits.sort_values("jan_spike")
    fig, ax = plt.subplots(figsize=(7.2, 0.22 * len(d) + 1.4))
    y = np.arange(len(d))
    colors = [C.GROUP_COLORS.get(g, C.INK_SOFT) for g in d["group"]]
    ax.barh(y, d["jan_spike"].values * 100, height=0.66, color=colors)
    ax.set_yticks(y, d.index, fontsize=7)
    ax.axvline(0, lw=0.9, color=C.INK)
    ax.xaxis.grid(True); ax.yaxis.grid(False)
    handles = [plt.Line2D([], [], marker="s", ls="", color=C.GROUP_COLORS[g],
                          label=C.GROUP_LABELS[g])
               for g in C.GROUP_ORDER if g in set(d["group"])]
    ax.legend(handles=handles, loc="lower right", fontsize=7.5)
    _tidy(ax, xlabel="January-specific spike (log points x100), smooth cycle removed",
          title="The ritual term, article by article")
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 6
def fig_rolling(roll: pd.DataFrame, path):
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    for g, sub in roll.groupby("group"):
        sub = sub.sort_values("mid")
        ax.plot(sub["mid"], sub["jan_spike"] * 100, lw=2,
                color=C.GROUP_COLORS[g], marker="o", ms=3.5,
                markeredgecolor="white", markeredgewidth=0.6,
                label=C.GROUP_LABELS[g])
        last = sub.iloc[-1]
        ax.annotate(C.GROUP_LABELS[g].split(" (")[0],
                    xy=(last["mid"], last["jan_spike"] * 100),
                    xytext=(6, 0), textcoords="offset points", va="center",
                    fontsize=7.5, color=C.GROUP_COLORS[g], fontweight="bold")
    ax.axhline(0, lw=0.9, color=C.INK)
    ax.legend(loc="upper right")
    _tidy(ax, ylabel="January-specific spike (log points x100)",
          xlabel=f"centre of a {C.ROLL_WINDOW_MONTHS}-month window",
          title="Is the January ritual fading? Rolling re-estimation")
    fig.autofmt_xdate()
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 7
def fig_heatmap(profiles: pd.DataFrame, meta: pd.DataFrame, path):
    order = []
    for g in C.GROUP_ORDER:
        order += sorted([a for a in profiles.columns if meta["group"].get(a) == g])
    M = profiles[order].reindex(range(1, 13)).T.values * 100
    lim = float(np.nanmax(np.abs(M)))
    fig, ax = plt.subplots(figsize=(7.2, 0.26 * len(order) + 1.6))
    im = ax.imshow(M, cmap="RdBu_r", vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(12), C.MONTH_NAMES)
    ax.set_yticks(range(len(order)), order, fontsize=7)
    for i, a in enumerate(order):
        g = meta["group"].get(a)
        ax.add_patch(plt.Rectangle((-1.4, i - 0.5), 0.6, 1.0, clip_on=False,
                                   color=C.GROUP_COLORS.get(g, C.INK_SOFT)))
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cb.set_label("seasonal index (log points x100)", color=C.INK_SOFT, fontsize=8)
    cb.outline.set_visible(False)
    _tidy(ax, title="Seasonal index by article and month (diverging: red high, blue low)")
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 8
def fig_source_comparison(cmp_df, path):
    """Wikipedia against Google Trends, group by group."""
    d = cmp_df.dropna(subset=["wikipedia", "google_trends"])
    labels = [C.GROUP_LABELS[g] for g in d.index]
    y = np.arange(len(d))[::-1]
    fig, ax = plt.subplots(figsize=(7.2, 0.62 * len(d) + 1.8))
    h = 0.3
    ax.barh(y + h / 2 + 0.03, d["wikipedia"] * 100, height=h,
            color=C.GROUP_COLORS["reference"], label="Wikipedia pageviews")
    ax.barh(y - h / 2 - 0.03, d["google_trends"] * 100, height=h,
            color=C.GROUP_COLORS["fitness_energy"], label="Google Trends")
    ax.axvline(0, lw=0.9, color=C.INK)
    for yi, (a, b) in zip(y, zip(d["wikipedia"] * 100, d["google_trends"] * 100)):
        for v, off in ((a, h / 2 + 0.03), (b, -h / 2 - 0.03)):
            ax.text(v + (0.4 if v >= 0 else -0.4), yi + off, f"{v:+.1f}",
                    va="center", ha="left" if v >= 0 else "right",
                    fontsize=7.5, color=C.INK)
    ax.set_yticks(y, labels, color=C.INK)
    ax.xaxis.grid(True); ax.yaxis.grid(False)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0))
    ax.margins(x=0.18, y=0.18)
    _tidy(ax, xlabel="mean January-specific spike (log points x100)",
          title="The two attention proxies disagree, and by a lot")
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- figure 9
def fig_celsius_lift(cel_tab, path):
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    x = cel_tab["year"].values
    v = (cel_tab["lift"].values - 1) * 100
    ax.bar(x, v, width=0.6, color=C.GROUP_COLORS["fitness_energy"])
    ax.axhline(0, lw=0.9, color=C.INK)
    for xi, vi in zip(x, v):
        ax.text(xi, vi + (2.5 if vi >= 0 else -2.5), f"{vi:+.0f}%",
                ha="center", va="bottom" if vi >= 0 else "top",
                fontsize=8, color=C.INK, fontweight="bold")
    ax.set_xticks(x, [str(int(i)) for i in x])
    ax.margins(y=0.2)
    _tidy(ax, ylabel="January vs preceding Oct-Dec, %",
          title="Celsius: the January lift has faded, but so has its growth rate")
    ax.annotate("the ratio contains trend as well as season,\nand the brand's trend decelerated over the same years",
                xy=(0.99, 0.97), xycoords="axes fraction", ha="right", va="top",
                fontsize=7.5, color=C.INK_SOFT, style="italic")
    fig.savefig(path)
    plt.close(fig)


# --------------------------------------------------------------- figure 10
def fig_group_bootstrap(boot, path):
    """January spike by group with year-block bootstrap intervals."""
    d = boot.copy()
    labels = [C.GROUP_LABELS.get(g, g) for g in d.index]
    y = np.arange(len(d))[::-1]
    lo = (d["jan_spike"] - d["ci_lo"]).values * 100
    hi = (d["ci_hi"] - d["jan_spike"]).values * 100
    fig, ax = plt.subplots(figsize=(7.4, 0.52 * len(d) + 1.8))
    ax.barh(y, d["jan_spike"].values * 100, height=0.6,
            color=[C.GROUP_COLORS.get(g, C.INK_SOFT) for g in d.index],
            xerr=np.vstack([lo, hi]),
            error_kw=dict(lw=1.1, ecolor=C.INK_SOFT, capsize=3))
    ax.axvline(0, lw=0.9, color=C.INK)
    for yi, v, h in zip(y, d["jan_spike"].values * 100, hi):
        ax.text(v + h + 1.2, yi, f"{v:+.1f}", va="center", ha="left",
                fontsize=8.5, color=C.INK, fontweight="bold")
    ax.set_yticks(y, labels, color=C.INK)
    ax.xaxis.grid(True); ax.yaxis.grid(False)
    ax.margins(x=0.14)
    _tidy(ax, xlabel="January-specific spike (log points x100), 95% year-block bootstrap",
          title="The January effect does reach beverages — just not these ones")
    fig.savefig(path)
    plt.close(fig)


# --------------------------------------------------------------- figure 11
def fig_method_flowchart(path):
    """The Layer 2 decomposition, as a diagram."""
    import matplotlib.patches as mpatches

    steps = [
        ("monthly pageviews\nor Trends interest", True, C.INK_SOFT),
        ("\u00f7 days in month   (Wikipedia only)", False, C.GROUP_COLORS["reference"]),
        ("\u00f7 common traffic index   (Wikipedia only)", False, C.GROUP_COLORS["reference"]),
        ("log, minus 13-month centred rolling median", False, C.GROUP_COLORS["mainstream_energy"]),
        ("median residual by calendar month", False, C.GROUP_COLORS["mainstream_energy"]),
        ("flag points >log(2.5) from their own\nmonth, then re-estimate", False, C.GROUP_COLORS["mainstream_energy"]),
        ("fit harmonics + January dummy\n(Huber M-regression)", False, C.GROUP_COLORS["fitness_energy"]),
    ]
    outputs = [
        ("annual amplitude and peak month\n= the weather", C.GROUP_COLORS["everyday_caffeine"]),
        ("January term \u03b3\n= the ritual", C.GROUP_COLORS["fitness_drink"]),
    ]

    W, H = 7.0, 7.6
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10 * H / W)
    ax.axis("off")
    ax.grid(False)

    cx, w, h, gap = 5.0, 6.6, 0.82, 0.40
    y = ax.get_ylim()[1] - 0.95

    for label, is_input, colour in steps:
        ax.add_patch(mpatches.FancyBboxPatch(
            (cx - w / 2, y - h), w, h,
            boxstyle="round,pad=0.03,rounding_size=0.10", linewidth=1.5,
            edgecolor=colour, facecolor=colour if is_input else "white"))
        ax.text(cx, y - h / 2, label, ha="center", va="center", fontsize=8.5,
                color="white" if is_input else C.INK,
                fontweight="bold" if is_input else "normal")
        ax.annotate("", xy=(cx, y - h - gap + 0.05), xytext=(cx, y - h - 0.03),
                    arrowprops=dict(arrowstyle="-|>", lw=1.2, color=C.INK_SOFT))
        y -= h + gap

    top = y + gap - 0.05          # bottom of the last box
    ow, oh = 4.3, 0.95
    ytop = top - 0.62             # top edge of the output boxes
    for dx, (label, colour) in zip((-2.45, 2.45), outputs):
        ax.annotate("", xy=(cx + dx, ytop + 0.02), xytext=(cx, top - 0.03),
                    arrowprops=dict(arrowstyle="-|>", lw=1.2, color=C.INK_SOFT))
        ax.add_patch(mpatches.FancyBboxPatch(
            (cx + dx - ow / 2, ytop - oh), ow, oh,
            boxstyle="round,pad=0.03,rounding_size=0.10", linewidth=1.5,
            edgecolor=colour, facecolor=colour))
        ax.text(cx + dx, ytop - oh / 2, label, ha="center", va="center",
                fontsize=8.5, color="white", fontweight="bold")

    ax.set_title("Layer 2: separating weather from ritual", loc="left", pad=14,
                 fontsize=11, fontweight="bold", color=C.INK)
    fig.savefig(path)
    plt.close(fig)

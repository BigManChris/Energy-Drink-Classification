"""The five figures. Thin marks, recessive gridlines, a legend whenever more
than one series is drawn, and marker shapes as well as colour on the scatter
so it still reads for a colour-blind viewer."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

from . import config as C

plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 150, "savefig.bbox": "tight",
    "font.size": 9, "font.family": "DejaVu Sans",
    "axes.edgecolor": C.GRID, "axes.labelcolor": C.INK,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": C.INK,
    "axes.grid": True, "grid.color": C.GRID, "grid.linewidth": 0.6,
    "xtick.color": C.INK_SOFT, "ytick.color": C.INK_SOFT,
    "legend.frameon": False, "legend.fontsize": 8,
})


def _tidy(ax, ylabel=None, xlabel=None, title=None):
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


def _repel(ax, xs, ys, texts, fontsize=6.8, iters=120, dy=0.9):
    """Place point labels and nudge overlapping ones apart."""
    fig = ax.figure
    fig.canvas.draw()
    arts = [ax.annotate(t, xy=(x, y), xytext=(5, 3), textcoords="offset points",
                        fontsize=fontsize, color=C.INK_SOFT, zorder=4)
            for x, y, t in zip(xs, ys, texts)]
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


# ------------------------------------------------------------------ fig 1
def fig_how_it_works(path):
    steps = [("monthly Google Trends interest", True, C.INK_SOFT),
             ("take logs, subtract a 13-month rolling median\n"
              "(removes growth, leaves the seasonal wiggle)", False,
              C.GROUP_COLORS["mainstream_energy"]),
             ("median wiggle for each calendar month\n"
              "(the typical January, February, ...)", False,
              C.GROUP_COLORS["mainstream_energy"]),
             ("fit waves + a January switch", False,
              C.GROUP_COLORS["fitness_energy"])]
    outputs = [("size and timing of the waves\n= the weather",
                C.GROUP_COLORS["everyday_caffeine"]),
               ("the January switch\n= the New Year bump",
                C.GROUP_COLORS["fitness_drink"])]

    W, H = 7.0, 5.6
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10 * H / W); ax.axis("off"); ax.grid(False)
    cx, w, h, gap = 5.0, 6.8, 1.0, 0.44
    y = ax.get_ylim()[1] - 0.9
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

    top = y + gap - 0.05
    ow, oh = 4.4, 1.0
    ytop = top - 0.58
    for dx, (label, colour) in zip((-2.4, 2.4), outputs):
        ax.annotate("", xy=(cx + dx, ytop + 0.02), xytext=(cx, top - 0.03),
                    arrowprops=dict(arrowstyle="-|>", lw=1.2, color=C.INK_SOFT))
        ax.add_patch(mpatches.FancyBboxPatch(
            (cx + dx - ow / 2, ytop - oh), ow, oh,
            boxstyle="round,pad=0.03,rounding_size=0.10", linewidth=1.5,
            edgecolor=colour, facecolor=colour))
        ax.text(cx + dx, ytop - oh / 2, label, ha="center", va="center",
                fontsize=8.5, color="white", fontweight="bold")
    ax.set_title("How the model splits a drink's year", loc="left", pad=12)
    fig.savefig(path); plt.close(fig)


# ------------------------------------------------------------------ fig 2
def fig_group_shapes(shapes, terms, groups, path):
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    x = np.arange(1, 13)
    for g in groups:
        cols = [c for c in shapes.columns if terms["group"].get(c) == g]
        if not cols:
            continue
        v = shapes[cols].mean(axis=1).reindex(x) * 100
        ax.plot(x, v.values, lw=2, color=C.GROUP_COLORS[g], marker="o", ms=4,
                markeredgecolor="white", markeredgewidth=0.7,
                label=C.GROUP_LABELS[g])
        ax.annotate(C.GROUP_LABELS[g], xy=(12, v.loc[12]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=7.5,
                    color=C.GROUP_COLORS[g], fontweight="bold")
    ax.axhline(0, lw=0.9, color=C.INK)
    ax.set_xticks(x, C.MONTH_NAMES); ax.set_xlim(0.6, 16.5)
    ax.legend(loc="upper right")
    _tidy(ax, ylabel="busier (+) or quieter (−) than usual, %",
          title="What each group's year looks like once growth is removed")
    fig.savefig(path); plt.close(fig)


# ------------------------------------------------------------------ fig 3
def fig_new_year_bump(conf, path):
    d = conf.copy()
    labels = [C.GROUP_LABELS.get(g, g) for g in d.index]
    y = np.arange(len(d))[::-1]
    lo = (d["new_year_bump"] - d["low_end"]).values * 100
    hi = (d["high_end"] - d["new_year_bump"]).values * 100
    fig, ax = plt.subplots(figsize=(7.4, 0.55 * len(d) + 1.8))
    ax.barh(y, d["new_year_bump"].values * 100, height=0.6,
            color=[C.GROUP_COLORS.get(g, C.INK_SOFT) for g in d.index],
            xerr=np.vstack([lo, hi]),
            error_kw=dict(lw=1.1, ecolor=C.INK_SOFT, capsize=3))
    ax.axvline(0, lw=0.9, color=C.INK)
    for yi, v, h in zip(y, d["new_year_bump"].values * 100, hi):
        ax.text(v + h + 1.2, yi, f"{v:+.0f}%", va="center", ha="left",
                fontsize=8.5, color=C.INK, fontweight="bold")
    ax.set_yticks(y, labels, color=C.INK)
    ax.xaxis.grid(True); ax.yaxis.grid(False); ax.margins(x=0.16)
    _tidy(ax, xlabel="how much busier January is than the waves predict, %",
          title="Fitness drinks have a New Year bump. Energy drinks do not.")
    fig.savefig(path); plt.close(fig)


# ------------------------------------------------------------------ fig 4
def fig_map(results, path):
    fig, ax = plt.subplots(figsize=(7.6, 5.4))
    for g, sub in results.groupby("group"):
        ax.scatter(sub["summer_or_winter"] * 100, sub["new_year_bump"] * 100,
                   s=48, color=C.GROUP_COLORS[g], marker=C.GROUP_MARKERS[g],
                   edgecolor="white", linewidth=0.8, zorder=3,
                   label=C.GROUP_LABELS[g])
    ax.axhline(0, lw=0.9, color=C.INK); ax.axvline(0, lw=0.9, color=C.INK)
    _tidy(ax, xlabel="peaks in winter  ←       →  peaks in summer",
          ylabel="New Year bump, %",
          title="Where each drink sits: weather on one axis, New Year on the other")
    ax.legend(loc="lower right", fontsize=7.5)
    ax.margins(x=0.12, y=0.10)
    _repel(ax, results["summer_or_winter"] * 100,
           results["new_year_bump"] * 100, results.index)
    fig.savefig(path); plt.close(fig)


# ------------------------------------------------------------------ fig 5
def fig_term_bumps(results, path):
    d = results.sort_values("new_year_bump")
    y = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(7.2, 0.24 * len(d) + 1.6))
    ax.barh(y, d["new_year_bump"].values * 100, height=0.66,
            color=[C.GROUP_COLORS.get(g, C.INK_SOFT) for g in d["group"]])
    ax.set_yticks(y, d.index, fontsize=7.5)
    ax.axvline(0, lw=0.9, color=C.INK)
    ax.xaxis.grid(True); ax.yaxis.grid(False)
    handles = [plt.Line2D([], [], marker="s", ls="", color=C.GROUP_COLORS[g],
                          label=C.GROUP_LABELS[g])
               for g in C.GROUP_ORDER if g in set(d["group"])]
    ax.legend(handles=handles, loc="lower right", fontsize=7.5)
    _tidy(ax, xlabel="New Year bump, %", title="Every term, one bar each")
    fig.savefig(path); plt.close(fig)


# ------------------------------------------------------------------ fig 6
def fig_shape_match(match, stability, groups, path):
    """Which group's year does each brand look like?"""
    brands = list(match.index)
    fig, axes = plt.subplots(1, len(brands), figsize=(2.6 * len(brands) + 1.4, 3.4),
                             sharex=True)
    axes = np.atleast_1d(axes)
    y = np.arange(len(groups))[::-1]
    for ax, b in zip(axes, brands):
        vals = [float(match.loc[b, g]) for g in groups]
        best = match.loc[b, "best_match"]
        colours = [C.GROUP_COLORS[g] if g == best else "#cfcfcf" for g in groups]
        ax.barh(y, vals, height=0.62, color=colours)
        ax.axvline(0, lw=0.9, color=C.INK)
        short = {"fitness_drink": "fitness drinks",
                 "fitness_ritual": "gym & supplements",
                 "mainstream_energy": "energy drinks",
                 "everyday_caffeine": "everyday caffeine",
                 "sports_hydration": "sports drinks"}
        pct = stability.loc[b, best] if b in stability.index else np.nan
        ax.set_title(f"{b}\n\u2192 {short[best]}" +
                     (f"  ({pct:.0%})" if pct == pct else ""),
                     loc="left", pad=8, fontsize=9.5)
        ax.set_xlim(-0.5, 1.0)
        ax.xaxis.grid(True); ax.yaxis.grid(False)
        _tidy(ax)
    axes[0].set_yticks(y, [C.GROUP_LABELS[g] for g in groups], fontsize=8,
                       color=C.INK)
    for ax in axes[1:]:
        ax.set_yticks(y, [""] * len(groups))
    fig.supxlabel("how much the brand's year looks like that group's year",
                  color=C.INK_SOFT, fontsize=9, y=-0.02)
    fig.savefig(path)
    plt.close(fig)

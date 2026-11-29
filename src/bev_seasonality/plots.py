"""The four figures. Thin marks, recessive gridlines, a legend whenever more
than one series is drawn."""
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

SHORT = {"fitness_drink": "fitness drinks", "fitness_ritual": "gym & supplements",
         "mainstream_energy": "energy drinks", "everyday_caffeine": "everyday caffeine",
         "sports_hydration": "sports drinks"}


def short(group: str) -> str:
    """A short label for a group, falling back to the full one."""
    return SHORT.get(group, C.GROUP_LABELS.get(group, group))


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


# ------------------------------------------------------------------ fig 1
def fig_how_it_works(path):
    steps = [("monthly Google Trends interest", True, C.INK_SOFT),
             ("take logs, subtract a 13-month rolling median\n"
              "(removes growth, leaves the seasonal wiggle)", False,
              C.GROUP_COLORS["mainstream_energy"]),
             ("median wiggle for each calendar month\n"
              "= the shape of that drink's year, in 12 numbers", False,
              C.GROUP_COLORS["mainstream_energy"]),
             ("correlate that shape against each group's average shape\n"
              "= which group does this drink look like?", False,
              C.GROUP_COLORS["fitness_energy"])]

    W, H = 7.2, 4.8
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10 * H / W); ax.axis("off"); ax.grid(False)
    cx, w, h, gap = 5.0, 7.4, 1.0, 0.5
    y = ax.get_ylim()[1] - 0.9
    for i, (label, is_input, colour) in enumerate(steps):
        ax.add_patch(mpatches.FancyBboxPatch(
            (cx - w / 2, y - h), w, h,
            boxstyle="round,pad=0.03,rounding_size=0.10", linewidth=1.6,
            edgecolor=colour,
            facecolor=colour if is_input or i == len(steps) - 1 else "white"))
        ax.text(cx, y - h / 2, label, ha="center", va="center", fontsize=8.5,
                color="white" if is_input or i == len(steps) - 1 else C.INK,
                fontweight="bold" if is_input or i == len(steps) - 1 else "normal")
        if i < len(steps) - 1:
            ax.annotate("", xy=(cx, y - h - gap + 0.05), xytext=(cx, y - h - 0.03),
                        arrowprops=dict(arrowstyle="-|>", lw=1.2, color=C.INK_SOFT))
        y -= h + gap
    ax.set_title("One shape per drink, then compare shapes", loc="left", pad=12)
    fig.savefig(path); plt.close(fig)


# ------------------------------------------------------------------ fig 2
def fig_group_shapes(shapes, terms, groups, path):
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    x = np.arange(1, 13)
    ends = []
    for g in groups:
        cols = [c for c in shapes.columns if terms["group"].get(c) == g]
        if not cols:
            continue
        v = shapes[cols].mean(axis=1).reindex(x) * 100
        ax.plot(x, v.values, lw=2, color=C.GROUP_COLORS[g], marker="o", ms=4,
                markeredgecolor="white", markeredgewidth=0.7,
                label=C.GROUP_LABELS[g])
        ends.append([g, float(v.loc[12])])

    # Two group lines can finish December almost on top of each other; nudge
    # the labels apart so both stay readable.
    ends.sort(key=lambda e: e[1])
    for i in range(1, len(ends)):
        ends[i][1] = max(ends[i][1], ends[i - 1][1] + 4.0)
    for g, ly in ends:
        ax.annotate(short(g), xy=(12, ly), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=7.5,
                    color=C.GROUP_COLORS[g], fontweight="bold")
    ax.axhline(0, lw=0.9, color=C.INK)
    ax.set_xticks(x, C.MONTH_NAMES); ax.set_xlim(0.6, 15.8)
    ax.legend(loc="upper right")
    _tidy(ax, ylabel="busier (+) or quieter (−) than usual, %",
          title="The shape of each group's year, once growth is removed")
    fig.savefig(path); plt.close(fig)


# ------------------------------------------------------------------ fig 3
def fig_which_group(match, across_years, across_windows, names, path):
    fig, axes = plt.subplots(1, len(names),
                             figsize=(3.0 * len(names) + 1.6, 3.6), sharex=True)
    fig.subplots_adjust(wspace=0.18, top=0.74)
    axes = np.atleast_1d(axes)
    y = np.arange(len(C.MATCH_GROUPS_ORDER))[::-1]
    for ax, n in zip(axes, names):
        vals = [float(match.loc[n, g]) for g in C.MATCH_GROUPS_ORDER]
        best = match.loc[n, "best_match"]
        settled = bool(across_windows.loc[n, "always_the_same"]) \
            if n in across_windows.index else False
        colours = [C.GROUP_COLORS[g] if (g == best and settled) else
                   (C.GROUP_COLORS[g] + "80" if g == best else "#d4d4d4")
                   for g in C.MATCH_GROUPS_ORDER]
        ax.barh(y, vals, height=0.62, color=colours)
        ax.axvline(0, lw=0.9, color=C.INK)
        pct = across_years.loc[n, best] if n in across_years.index else np.nan
        tag = f"→ {short(best)}" if settled else f"leans {short(best)}"
        sub = f"{pct:.0%} of redraws" if pct == pct else ""
        note = sub if settled else (sub + " · not settled").strip(" ·")
        ax.set_title(f"{n}\n{tag}\n{note}", loc="left", pad=8, fontsize=9)
        ax.set_xlim(-0.6, 1.05)
        ax.xaxis.grid(True); ax.yaxis.grid(False)
        _tidy(ax)
    axes[0].set_yticks(y, [short(g) for g in C.MATCH_GROUPS_ORDER], fontsize=8,
                       color=C.INK)
    for ax in axes[1:]:
        ax.set_yticks(y, [""] * len(C.MATCH_GROUPS_ORDER))
    fig.supxlabel("how much the drink's year looks like that group's year",
                  color=C.INK_SOFT, fontsize=9, y=-0.04)
    fig.savefig(path); plt.close(fig)


# ------------------------------------------------------------------ fig 4
def fig_all_terms(match, terms, path):
    order = []
    for g in C.GROUP_ORDER:
        order += sorted([t for t in match.index if terms["group"].get(t) == g])
    M = match.loc[order, C.MATCH_GROUPS_ORDER].astype(float).values
    fig, ax = plt.subplots(figsize=(6.4, 0.26 * len(order) + 1.8))
    im = ax.imshow(M, cmap="RdBu_r", vmin=-1, vmax=1, aspect="auto")
    ax.set_xticks(range(len(C.MATCH_GROUPS_ORDER)),
                  [short(g) for g in C.MATCH_GROUPS_ORDER], rotation=30,
                  ha="right", fontsize=8)
    ax.set_yticks(range(len(order)), order, fontsize=7.5)
    for i, t in enumerate(order):
        g = terms["group"].get(t)
        ax.add_patch(plt.Rectangle((len(C.MATCH_GROUPS_ORDER) - 0.42, i - 0.5),
                                   0.30, 1.0, clip_on=False,
                                   color=C.GROUP_COLORS.get(g, C.INK_SOFT)))
        j = int(np.argmax(M[i]))
        ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                   edgecolor=C.INK, linewidth=1.4))
    ax.grid(False)
    ax.set_xlim(-0.5, len(C.MATCH_GROUPS_ORDER) - 0.5)
    ax.annotate("the group each\nterm was put in",
                xy=(len(C.MATCH_GROUPS_ORDER) - 0.27, len(order) - 0.3),
                ha="center", va="top", fontsize=6.5, color=C.INK_SOFT,
                annotation_clip=False)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.10)
    cb.set_label("looks like", color=C.INK_SOFT, fontsize=8)
    cb.outline.set_visible(False)
    _tidy(ax, title="Every term against every group (best match boxed)")
    fig.savefig(path); plt.close(fig)

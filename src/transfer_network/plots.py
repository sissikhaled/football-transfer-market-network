"""Shared figure styling and plots (static PNGs for the slides).

Colour rules: sequential magnitude = one hue (blue ramp) light -> dark; text in neutral ink,
never in series colours; recessive axes/grid.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm

from .config import FIGURES_DIR

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
BLUE_RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
SEQ_BLUE = LinearSegmentedColormap.from_list("seq_blue", BLUE_RAMP)
# Categorical slots in fixed order (validated palette). Max 3 series per panel for all-pairs safety.
CAT = ["#2a78d6", "#eb6834", "#1baf7a"]
NEUTRAL = "#a3a29c"  # reference / null-model marks


def share_heatmap(ax, matrix: pd.DataFrame, title: str, xlabel: str = "", ylabel: str = "",
                  value_fmt=lambda v: f"{v:.0%}", counts: pd.DataFrame | None = None):
    """Linear sequential heatmap (blue ramp) with a label in every cell.
    If `counts` is given, cells show the count and colour shows the (row) share."""
    vals = matrix.to_numpy(dtype=float)
    ax.imshow(vals, cmap=SEQ_BLUE, vmin=0, vmax=max(vals.max(), 1e-9), aspect="auto")
    ax.set_xticks(range(matrix.shape[1]), matrix.columns, rotation=30, ha="right")
    ax.set_yticks(range(matrix.shape[0]), matrix.index)
    ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left", fontsize=10.5)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    vmax = max(vals.max(), 1e-9)
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            txt = str(int(counts.iat[i, j])) if counts is not None else value_fmt(vals[i, j])
            ax.text(j, i, txt, ha="center", va="center", fontsize=8.5,
                    color="white" if vals[i, j] / vmax > 0.55 else INK)


def lines(ax, data: dict[str, "pd.Series"], title: str, ylabel: str = "", fmt=None,
          ref: "pd.Series | None" = None, ref_label: str = "", ref_band: "pd.Series | None" = None):
    """Up to 3 series as 2px lines with markers and direct end labels; optional grey reference
    series (e.g. a null model) with a ±band. Season starts on the x axis, shown as '15/16'."""
    for i, (label, s) in enumerate(data.items()):
        ax.plot(s.index, s.values, color=CAT[i], lw=2, marker="o", ms=4, label=label)
        ax.annotate(label, (s.index[-1], s.values[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=INK_2)
    if ref is not None:
        ax.plot(ref.index, ref.values, color=NEUTRAL, lw=2, ls="--", label=ref_label)
        if ref_band is not None:
            ax.fill_between(ref.index, ref - ref_band, ref + ref_band, color=NEUTRAL, alpha=0.25, lw=0)
        ax.annotate(ref_label, (ref.index[-1], ref.values[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=INK_2)
    seasons = list(next(iter(data.values())).index)
    ax.set_xticks(seasons[::2], [f"{str(s)[2:]}/{str(s + 1)[2:]}" for s in seasons[::2]])
    ax.set_title(title, loc="left", fontsize=10.5)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    if fmt:
        ax.yaxis.set_major_formatter(fmt)
    ax.set_xlim(seasons[0] - 0.3, seasons[-1] + 2.2)  # room for end labels


def use_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
        "text.color": INK, "axes.titlecolor": INK, "axes.grid": False, "grid.color": GRID,
        "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
        "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110,
    })


def save(fig, name: str) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES_DIR / f"{name}.png", dpi=200, bbox_inches="tight")


def flow_heatmap(matrix: pd.DataFrame, title: str, min_label: float = 0.01):
    """Heatmap of a seller (rows) x buyer (columns) share matrix, log colour scale.

    Cells >= `min_label` get a percentage label; ink switches to white on dark cells.
    """
    use_style()
    vals = matrix.to_numpy(dtype=float)
    pos = vals[vals > 0]
    norm = LogNorm(vmin=max(pos.min(), 1e-4), vmax=pos.max())
    fig, ax = plt.subplots(figsize=(1.0 + 0.42 * matrix.shape[1], 0.8 + 0.38 * matrix.shape[0]))
    shown = np.where(vals > 0, vals, np.nan)
    im = ax.imshow(shown, cmap=SEQ_BLUE, norm=norm, aspect="auto")
    ax.set_xticks(range(matrix.shape[1]), matrix.columns, rotation=60, ha="right")
    ax.set_yticks(range(matrix.shape[0]), matrix.index)
    ax.set_xlabel("buying league (player destination)")
    ax.set_ylabel("selling league (player origin)")
    ax.set_title(title, loc="left")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            v = vals[i, j]
            if v >= min_label:
                dark = norm(v) > 0.6
                ax.text(j, i, f"{v:.0%}" if v >= 0.1 else f"{v:.1%}", ha="center", va="center",
                        fontsize=7, color="white" if dark else INK)
    cb = fig.colorbar(im, ax=ax, shrink=0.6, pad=0.01)
    cb.set_label("share of all paid fees (log scale)", color=INK_2)
    cb.outline.set_visible(False)
    fig.tight_layout()
    return fig

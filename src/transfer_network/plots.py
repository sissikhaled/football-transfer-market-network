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

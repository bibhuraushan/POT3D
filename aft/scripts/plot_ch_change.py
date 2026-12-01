"""Figure 3: how far-side data changes the MAPFL coronal holes (open vs closed at r = 1), one panel.

Usage: uv run aft/scripts/plot_ch_change.py 20110611_0000 fs1 fs0
Arguments: date, run with far-side data, run without. Reads <run>/ofm_<date>_<run>.h5 (open = |value| == 1) and writes
figures/ch_change_<date>.png.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
from plot_ch_map import (
    AFT_DIR,
    COLORS,
    STYLE,
    date_title,
    draw_earth_view,
    earth_l0,
    format_map_axes,
    read_ch_map,
    save,
)

# Class index: 0 closed in both, 1 open only with far-side, 2 open only without, 3 open in both.
CLASS_NAMES = ["Closed in both", "Open with far-side only", "Open without far-side only", "Open in both"]
CLASS_COLORS = ["white", COLORS["green"], COLORS["orange"], COLORS["gray"]]


def change_classes(ch_with: np.ndarray, ch_without: np.ndarray) -> np.ndarray:
    """Class map (see CLASS_NAMES) from two CH maps on the same grid."""
    return (np.abs(ch_with) == 1).astype(int) + 2 * (np.abs(ch_without) == 1)


def far_side_spans(l0: float) -> list[tuple[float, float]]:
    """Longitude intervals [deg] more than 90 deg from the central meridian l0, split at 360."""
    start = (l0 + 90) % 360
    end = start + 180
    return [(start, end)] if end <= 360 else [(start, 360.0), (0.0, end - 360)]


def plot_ch_change(date_tag: str, run_with: str, run_without: str) -> Path:
    phi, lat, ch_with = read_ch_map(AFT_DIR / run_with / f"ofm_{date_tag}_{run_with}.h5")
    _, _, ch_without = read_ch_map(AFT_DIR / run_without / f"ofm_{date_tag}_{run_without}.h5")
    classes = change_classes(ch_with, ch_without)
    l0 = earth_l0(date_tag)

    plt.style.use(STYLE)
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    cmap = ListedColormap(CLASS_COLORS)
    ax.pcolormesh(phi, lat, classes, cmap=cmap, norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5], cmap.N))
    for start, end in far_side_spans(l0):
        ax.axvspan(start, end, color="k", alpha=0.08, lw=0)
    draw_earth_view(ax, l0)
    format_map_axes(ax)

    handles = [Patch(facecolor=c, edgecolor="0.4", label=n) for c, n in zip(CLASS_COLORS, CLASS_NAMES)]
    handles.append(Patch(facecolor="k", alpha=0.15, label="Far side"))
    # Bottom row below the x label: legend from the left edge, date at the right edge.
    row_y = -0.22
    ax.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(0.0, row_y),
        borderaxespad=0,
        handlelength=1.5,
        ncol=3,
        fontsize=13,
        columnspacing=1.2,
    )
    ax.text(1.0, row_y, date_title(date_tag), transform=ax.transAxes, ha="right", va="center")
    return save(fig, f"ch_change_{date_tag}.png")


if __name__ == "__main__":
    print(plot_ch_change(sys.argv[1], sys.argv[2], sys.argv[3]))

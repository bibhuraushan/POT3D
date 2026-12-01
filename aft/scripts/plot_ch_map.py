"""Shared style and helpers for the AFT coronal hole slide figures, and figure 1: MAPFL CH maps side by side.

Usage: uv run aft/scripts/plot_ch_map.py 20110611_0000 fs0 fs1
Reads <run>/ofm_<date>_<run>.h5 for each run and writes figures/ch_map_<date>.png.
Style follows bkj_style.mplstyle loosely (serif Times, ticks in on all sides, minor ticks, frameless legends), scaled
for 16:9 PowerPoint slides; mathtext instead of LaTeX.
"""

import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import h5py
import matplotlib

matplotlib.use("Agg")
import astropy.units as u
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MultipleLocator
from matplotlib.transforms import blended_transform_factory
from sunpy.coordinates import sun

AFT_DIR = Path(__file__).resolve().parent.parent
LABELS = {"fs0": "Without far-side", "fs1": "With far-side"}
COLORS = {"blue": "#0C5DA5", "green": "#00B945", "orange": "#FF9500", "red": "#FF2C00", "gray": "#9e9e9e"}
STYLE: dict[str, Any] = {
    "font.family": "serif",
    "font.serif": ["Times", "Times New Roman"],
    "mathtext.fontset": "stix",
    "font.size": 16,
    "axes.linewidth": 1.0,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "xtick.major.size": 5,
    "ytick.major.size": 5,
    "xtick.minor.size": 2.5,
    "ytick.minor.size": 2.5,
    "xtick.major.width": 1.0,
    "ytick.major.width": 1.0,
    "legend.frameon": False,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.05,
}
BOTTOM_ROW_Y = -0.3  # legend and date row, in axes fraction below the maps
EARTH_VIEW_ALPHA = 0.4
EARTH_VIEW_HANDLES = [
    Line2D([], [], color="k", lw=1.5, alpha=EARTH_VIEW_ALPHA, label="Central meridian"),
    Line2D([], [], color="k", lw=1.2, ls="--", alpha=EARTH_VIEW_ALPHA, label=r"Limbs ($\pm 90^\circ$)"),
]

# Figure 1 classes: MAPFL value -1 open (Br < 0), 0 closed, +1 open (Br > 0); +-2 are clipped to +-1.
CH_COLORS = [COLORS["blue"], "#f2f2f2", COLORS["red"]]
CH_NAMES = [r"Open, $-B_r$", "Closed", r"Open, $+B_r$"]


def read_ch_map(in_file: Path):
    with h5py.File(in_file, "r") as f:
        ch = f["Data"][:]
        phi = np.rad2deg(f["dim1"][:])
        lat = 90.0 - np.rad2deg(f["dim2"][:])
    return phi, lat, ch


def date_title(date_tag: str) -> str:
    return datetime.strptime(date_tag, "%Y%m%d_%H%M").strftime("%Y-%m-%d %H:%M UT")


def earth_l0(date_tag: str) -> float:
    """Carrington longitude [deg] of the central meridian seen from Earth at YYYYMMDD_HHMM."""
    return sun.L0(datetime.strptime(date_tag, "%Y%m%d_%H%M")).to_value(u.deg)


def draw_earth_view(ax, l0: float):
    """Central meridian seen from Earth (solid) and the limbs at +-90 deg (dashed)."""
    ax.axvline(l0, color="k", lw=1.5, alpha=EARTH_VIEW_ALPHA)
    for limb in (l0 - 90, l0 + 90):
        ax.axvline(limb % 360, color="k", lw=1.2, ls="--", alpha=EARTH_VIEW_ALPHA)


def format_map_axes(ax, ylabel: bool = True):
    """Full-sphere Carrington map axes: equal aspect, ticks every 60/30 deg with minor ticks."""
    ax.set_xlim(0, 360)
    ax.set_ylim(-90, 90)
    ax.set_aspect("equal")
    ax.xaxis.set_major_locator(MultipleLocator(60))
    ax.xaxis.set_minor_locator(MultipleLocator(15))
    ax.yaxis.set_major_locator(MultipleLocator(30))
    ax.yaxis.set_minor_locator(MultipleLocator(15))
    ax.set_xlabel(r"Carrington longitude [$^\circ$]")
    if ylabel:
        ax.set_ylabel(r"Latitude [$^\circ$]")


def two_panel_figure(date_tag: str, runs: list[str], height: float = 4.0):
    """Slide-wide figure with one map per run side by side, centred panel titles (a), (b) from LABELS,
    date in the bottom-right corner."""
    plt.style.use(STYLE)
    fig, axes = plt.subplots(1, len(runs), figsize=(13, height), sharey=True, layout="constrained")
    for k, (ax, run) in enumerate(zip(axes, runs)):
        format_map_axes(ax, ylabel=k == 0)
        ax.set_title(f"({chr(97 + k)}) {LABELS.get(run, run)}")
    fig.text(1.0, BOTTOM_ROW_Y, date_title(date_tag), transform=bottom_row(fig, axes), ha="right", va="center")
    return fig, axes


def bottom_row(fig, axes):
    """Transform for the row below the x labels: x in figure fraction, y in axes fraction of the maps."""
    return blended_transform_factory(fig.transFigure, axes[0].transAxes)


def save(fig, name: str) -> Path:
    out_file = AFT_DIR / "figures" / name
    out_file.parent.mkdir(exist_ok=True)
    fig.savefig(out_file)
    return out_file


def plot_ch_maps(date_tag: str, runs: list[str]) -> Path:
    fig, axes = two_panel_figure(date_tag, runs)
    l0 = earth_l0(date_tag)
    for ax, run in zip(axes, runs):
        phi, lat, ch = read_ch_map(AFT_DIR / run / f"ofm_{date_tag}_{run}.h5")
        classes = np.clip(ch, -1, 1)
        ax.pcolormesh(phi, lat, classes, cmap=ListedColormap(CH_COLORS), norm=BoundaryNorm([-1.5, -0.5, 0.5, 1.5], 3))
        draw_earth_view(ax, l0)
    handles = [Patch(facecolor=c, edgecolor="0.4", label=n) for c, n in zip(CH_COLORS, CH_NAMES)]
    fig.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(0.0, BOTTOM_ROW_Y),
        bbox_transform=axes[0].transAxes,
        borderaxespad=0,
        handlelength=1.5,
        ncol=3,
    )
    return save(fig, f"ch_map_{date_tag}.png")


if __name__ == "__main__":
    print(plot_ch_maps(sys.argv[1], sys.argv[2:]))

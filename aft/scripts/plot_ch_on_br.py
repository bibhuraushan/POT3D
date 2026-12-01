"""Figure 2: MAPFL coronal hole boundaries on the input Br map that POT3D used, runs side by side.

Usage: uv run aft/scripts/plot_ch_on_br.py 20110611_0000 fs0 fs1
Input map: br0file from <run>/pot3d.dat. CH map: <run>/ofm_<date>_<run>.h5 (open = |value| == 1).
Writes figures/ch_br_<date>.png.
"""

import sys
from pathlib import Path

import h5py
import numpy as np
from plot_ch_map import (
    AFT_DIR,
    COLORS,
    draw_earth_view,
    earth_l0,
    read_ch_map,
    save,
    two_panel_figure,
)

BR_MAX = 20.0  # colour saturation [G]
BOUNDARY_COLOR = COLORS["green"]


def read_input_br(run_dir: Path):
    """Read the PSI Br map named by br0file in pot3d.dat; returns phi, lat in deg and Br (lat, phi) in G."""
    line = next(s for s in (run_dir / "pot3d.dat").read_text().splitlines() if s.strip().startswith("br0file"))
    br0file = line.split("=", 1)[1].strip().strip("'\"")
    with h5py.File(run_dir / br0file, "r") as f:
        br = f["Data"][:].T  # (theta, phi)
        lat = 90.0 - np.rad2deg(f["dim1"][:])
        phi = np.rad2deg(f["dim2"][:])
    return phi, lat, br


def plot_ch_on_br(date_tag: str, runs: list[str]) -> Path:
    fig, axes = two_panel_figure(date_tag, runs)
    l0 = earth_l0(date_tag)
    for ax, run in zip(axes, runs):
        phi, lat, br = read_input_br(AFT_DIR / run)
        c_phi, c_lat, ch = read_ch_map(AFT_DIR / run / f"ofm_{date_tag}_{run}.h5")
        mesh = ax.pcolormesh(phi, lat, br, cmap="RdBu_r", vmin=-BR_MAX, vmax=BR_MAX, rasterized=True)
        ax.contour(c_phi, c_lat, (np.abs(ch) == 1).astype(float), levels=[0.5], colors=BOUNDARY_COLOR, linewidths=1.3)
        draw_earth_view(ax, l0)
    cax = axes[-1].inset_axes((1.03, 0.0, 0.025, 1.0))  # colour bar exactly as tall as the map
    cb = fig.colorbar(mesh, cax=cax, extend="both")
    cb.set_label(r"$B_r$ [G]")
    return save(fig, f"ch_br_{date_tag}.png")


if __name__ == "__main__":
    print(plot_ch_on_br(sys.argv[1], sys.argv[2:]))

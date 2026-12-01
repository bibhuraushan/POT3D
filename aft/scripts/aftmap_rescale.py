"""Rescale AFT maps to a coarser full-sphere longitude-latitude grid, keeping net flux and axial dipole moment.

    uv run aft/scripts/aftmap_rescale.py [AFTmap_*.h5 ...]

Method (details and references in rescale_method.md):
  1. Conservative rebin: each new cell is the solid-angle-weighted mean of the old cells it overlaps. Latitude
     overlaps are taken in mu = sin(lat), the equal-area coordinate, longitude overlaps in longitude, so the remap is
     B_new = W_lat @ B @ W_lon.T and the net flux sum(B dOmega) is kept to round-off.
  2. Dipole correction: add c * mu_cell (zero net flux on a symmetric grid) so that the axial dipole
     D = 3/(4 pi) sum(B mu_cell dOmega) equals that of the input map; c is ~1e-4 G.
Both grids are uniform in latitude and longitude and cover the whole sphere, cell edges at -90..90 and 0..360 deg, as
in the AFT maps (1024 x 512, CAR, 0.3516 deg). Unsigned flux is not conserved: mixed polarities cancel inside the
larger cells (6-17 % loss from 1024 x 512 to 360 x 180).

Run as a script, it prints the relative change of net flux, unsigned flux and axial dipole for the given maps
(default: FILES).
"""

import sys
from pathlib import Path

import h5py
import numpy as np

AFTMAP_DIR = Path.home() / "research/data/simulations/aft/aftmaps"
FILES = (
    "2010/06/AFTmap_20100601_0000.h5",
    "2014/04/AFTmap_20140401_0000.h5",
    "2019/12/AFTmap_20191201_0000.h5",
    "2024/08/AFTmap_20240801_0000.h5",
)
SHAPE_OUT = (180, 360)  # (lat, lon), 1 deg


def read_aftmap(path):
    """B_r (G) on the AFT grid, rows = latitude from south to north, columns = Carrington longitude from 0."""
    with h5py.File(path) as f:
        return f["maps/aftmap"][()].astype(float)


def mu_edges(nlat):
    """Cell edges in mu = sin(lat) of a grid uniform in latitude from -90 to 90 deg."""
    return np.sin(np.radians(np.linspace(-90, 90, nlat + 1)))


def cell_geometry(shape):
    """Solid angle dOmega (sr, shape) and cell-mean mu (nlat, 1) of a full-sphere uniform lon-lat grid."""
    nlat, nlon = shape
    mu = mu_edges(nlat)
    domega = np.broadcast_to(np.diff(mu)[:, None] * (2 * np.pi / nlon), shape)
    return domega, ((mu[1:] + mu[:-1]) / 2)[:, None]


def moments(b):
    """Net flux and unsigned flux (G sr; times R_sun^2 for Mx) and axial dipole moment (G) of map b."""
    domega, mu = cell_geometry(b.shape)
    return {
        "net": (b * domega).sum(),
        "unsigned": (np.abs(b) * domega).sum(),
        "dipole": 3 / (4 * np.pi) * (b * mu * domega).sum(),
    }


def overlap(old_edges, new_edges):
    """Matrix (new, old): length of overlap of each new and old interval over the new interval's length."""
    lo = np.maximum(new_edges[:-1, None], old_edges[None, :-1])
    hi = np.minimum(new_edges[1:, None], old_edges[None, 1:])
    return np.clip(hi - lo, 0, None) / np.diff(new_edges)[:, None]


def rescale(b, shape=SHAPE_OUT, keep_dipole=True):
    """Map b (lat, lon) on a full-sphere uniform lon-lat grid rebinned to shape, net flux kept to round-off; with
    keep_dipole, the axial dipole too (step 2 in the module docstring)."""
    w_lat = overlap(mu_edges(b.shape[0]), mu_edges(shape[0]))
    w_lon = overlap(np.linspace(0, 360, b.shape[1] + 1), np.linspace(0, 360, shape[1] + 1))
    out = w_lat @ b @ w_lon.T
    if keep_dipole:
        domega, mu = cell_geometry(shape)
        unit = 3 / (4 * np.pi) * (mu**2 * domega).sum()  # dipole of the map mu
        out += (moments(b)["dipole"] - moments(out)["dipole"]) / unit * mu
    return out


def main():
    paths = [Path(p) for p in sys.argv[1:]] or [AFTMAP_DIR / f for f in FILES]
    print(f"{'map':28s} {'shape':>10s} {'net':>10s} {'unsigned':>10s} {'dipole':>10s}")
    for path in paths:
        b = read_aftmap(path)
        ref = moments(b)
        new = moments(rescale(b))
        print(f"{path.name:28s} {b.shape!s:>10s} " + " ".join(f"{v:10.4g}" for v in ref.values()))
        print(f"{'  relative change':28s} {SHAPE_OUT!s:>10s} " + " ".join(f"{new[k] / ref[k] - 1:+10.1e}" for k in ref))


if __name__ == "__main__":
    main()

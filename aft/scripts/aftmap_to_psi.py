"""Save AFT maps as PSI-standard HDF5 files, on the AFT grid or rescaled to 1 deg (aftmap_rescale.rescale).

    uv run aft/scripts/aftmap_to_psi.py AFTmap_YYYYMMDD_HHMM.h5 [...] [--out-dir DIR] [--rescale] [--smooth SIGMA_DEG]

Input: AFT map HDF5 (maps/aftmap = B_r in G, rows = latitude south to north, columns = Carrington longitude from 0).
By default the map keeps the AFT grid (512 x 1024 cells of 0.3516 deg) and only the HDF5 layout changes; with
--rescale it is first rebinned to 180 x 360 cells keeping net flux and axial dipole (rescale_method.md).
With --smooth SIGMA_DEG it is first Gaussian-smoothed (width SIGMA_DEG in lat and lon, periodic in lon).
Output: DIR/<input stem>_psi_<n_theta>x<n_phi>[_smooth<SIGMA>deg].h5 in the layout of PSI map files (e.g. br_hmi_synoptic_*_181x361.h5):
  Data  float32, h5py shape (n_phi, n_theta), B_r in G; DIMENSION_LABELS dim1, dim2
  dim1  float32 (n_theta,), dimension scale: colatitude theta (rad), north pole = 0
  dim2  float32 (n_phi,), dimension scale: Carrington longitude phi (rad)
with dim1 attached to Data's first dimension and dim2 to its second, as in the PSI example. Unlike that example, which
holds values on mesh points (poles and phi = 2 pi included), the scales here are the cell centres of the input grid
(AFT and rescaled maps are cell values).
"""

import argparse
from pathlib import Path

import h5py
import numpy as np
from aftmap_rescale import read_aftmap, rescale
from scipy.ndimage import gaussian_filter


def write_psi(path, br):
    """Write br (lat south-to-north, lon) as a PSI HDF5 file on cell-centred theta, phi scales."""
    nlat, nlon = br.shape
    theta = np.radians(np.linspace(0, 180, 2 * nlat + 1)[1::2]).astype(np.float32)  # colatitude, north first
    phi = np.radians(np.linspace(0, 360, 2 * nlon + 1)[1::2]).astype(np.float32)
    with h5py.File(path, "w") as f:
        data = f.create_dataset("Data", data=br[::-1].T.astype(np.float32))  # (phi, theta), theta from north
        for i, (name, scale) in enumerate((("dim1", theta), ("dim2", phi))):
            f[name] = scale
            f[name].make_scale(name)
            data.dims[i].label = name
            data.dims[i].attach_scale(f[name])


def smooth(br, sigma_deg):
    """Gaussian smoothing with width sigma_deg in latitude and longitude; periodic in longitude."""
    nlat, nlon = br.shape
    sigma = (sigma_deg * nlat / 180, sigma_deg * nlon / 360)
    return gaussian_filter(br, sigma, mode=("nearest", "wrap"))  # pyright: ignore[reportArgumentType]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+", type=Path, help="AFT map HDF5 files")
    ap.add_argument("--out-dir", type=Path, default=Path("."), help="output directory (default: current)")
    ap.add_argument("--rescale", action="store_true", help="rebin to 180 x 360 (1 deg) first")
    ap.add_argument("--smooth", type=float, default=0, help="Gaussian smoothing width in deg, applied before rescale")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for path in args.files:
        br = read_aftmap(path)
        suffix = ""
        if args.smooth > 0:
            br = smooth(br, args.smooth)
            suffix = f"_smooth{args.smooth:g}deg"
        if args.rescale:
            br = rescale(br)
        out = args.out_dir / f"{path.stem}_psi_{br.shape[0]}x{br.shape[1]}{suffix}.h5"
        write_psi(out, br)
        print(out)


if __name__ == "__main__":
    main()

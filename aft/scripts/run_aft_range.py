"""Run the AFT far-side pair pipeline (run_aft_pair.sh) for every map between two dates.

Usage: set START, END (YYYYMMDD_HHMM, both included) and STEP_HOURS below, then
    uv run aft/scripts/run_aft_range.py
Pipeline settings live in run_aft_pair.sh.
"""

import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path

START = "20110530_0000"
END = "20110603_1200"
STEP_HOURS = 12

SCRIPT_DIR = Path(__file__).resolve().parent
PAIR_SCRIPT = SCRIPT_DIR / "run_aft_pair.sh"
DATA_DIR = Path.home() / "research/data/simulations/aft/sdo_far/data"
MAP_DIRS = ("aftmaps_fs0", "aftmaps_fs1_20260531")  # same as MAP_A, MAP_B in run_aft_pair.sh
FMT = "%Y%m%d_%H%M"


def date_tags(start: str, end: str, step_hours: float) -> list[str]:
    t, t_end = datetime.strptime(start, FMT), datetime.strptime(end, FMT)
    tags = []
    while t <= t_end:
        tags.append(t.strftime(FMT))
        t += timedelta(hours=step_hours)
    return tags


def aft_maps(tag: str) -> list[Path]:
    return [DATA_DIR / d / tag[:4] / tag[4:6] / f"AFTmap_{tag}.h5" for d in MAP_DIRS]


def main():
    tags = date_tags(START, END, STEP_HOURS)
    done, skipped, failed = [], [], []
    t0 = time.time()
    for k, tag in enumerate(tags, 1):
        print(f"\n#### {k}/{len(tags)}  {tag}", flush=True)
        missing = [p for p in aft_maps(tag) if not p.exists()]
        if missing:
            print(f"  skipped, missing AFT map: {missing[0]}")
            skipped.append(tag)
        elif subprocess.run([str(PAIR_SCRIPT), tag], check=False).returncode == 0:
            done.append(tag)
        else:
            failed.append(tag)

    print(f"\n#### Summary: {len(tags)} dates in {(time.time() - t0) / 60:.1f} min")
    for name, group in (("done", done), ("skipped", skipped), ("failed", failed)):
        print(f"  {name:8s} {len(group):4d}  {' '.join(group)}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()

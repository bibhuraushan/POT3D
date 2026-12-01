#!/usr/bin/env bash
# Usage: aft/scripts/run_aft_pair.sh [YYYYMMDD_HHMM]
set -euo pipefail

# --- settings ---
DATE=${1:-20110603_0000}
CH_MAP_R=1.0   # radius of the CH map [Rs]
SMOOTH=2       # Gaussian smoothing of the AFT map [deg], 0 = none
REGRID=true   # true: rebin the AFT map to 180 x 360 (1 deg) before POT3D
NP=${NP:-8}    # MPI ranks for POT3D

DATA_DIR=$HOME/research/data/simulations/aft/sdo_far/data
MAP_A=$DATA_DIR/aftmaps_fs0/${DATE:0:4}/${DATE:4:2}/AFTmap_${DATE}.h5             # without far-side, panel (a)
MAP_B=$DATA_DIR/aftmaps_fs1_20260531/${DATE:0:4}/${DATE:4:2}/AFTmap_${DATE}.h5   # with far-side, panel (b)
NAME_A=fs0
NAME_B=fs1

AFT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REPO_DIR="$(dirname "$AFT_DIR")"
TEMPLATE_DIR="$AFT_DIR"   # pot3d.dat and mapfl.in templates
FIG_DIR="$AFT_DIR/figures"
LOG="$AFT_DIR/run_${DATE}.log"   # all tool output of this run

source "$REPO_DIR/setenv.sh"   # puts pot3d and mapfl on PATH

# --- colours (only when printing to a terminal) ---
if [ -t 1 ]; then
  BOLD=$'\e[1m' DIM=$'\e[2m' RED=$'\e[31m' GREEN=$'\e[32m' YELLOW=$'\e[33m' CYAN=$'\e[36m' RESET=$'\e[0m'
else
  BOLD='' DIM='' RED='' GREEN='' YELLOW='' CYAN='' RESET=''
fi

header() { printf '\n%s%s%s\n' "$BOLD$CYAN" "$1" "$RESET"; }

# Run a command with output appended to LOG; print label, status and time; on failure show the log tail and stop.
step() {
  local label=$1
  shift
  local start=$SECONDS
  printf '  %-26s' "$label"
  printf '\n===== %s (%s) =====\n' "$label" "$PWD" >>"$LOG"
  if "$@" >>"$LOG" 2>&1; then
    printf '%s✓%s %s(%ds)%s\n' "$GREEN" "$RESET" "$DIM" $((SECONDS - start)) "$RESET"
  else
    printf '%s✗ failed%s %s(%ds)%s\n' "$RED" "$RESET" "$DIM" $((SECONDS - start)) "$RESET"
    printf '%s--- last lines of %s ---%s\n' "$YELLOW" "$LOG" "$RESET"
    tail -20 "$LOG"
    exit 1
  fi
}

# Convert one AFT map, then run POT3D and MAPFL in aft/<name>.
run_case() {
  local map=$1 name=$2
  local run_dir="$AFT_DIR/$name"
  mkdir -p "$run_dir"
  cd "$run_dir"

  local opts=(--smooth "$SMOOTH")
  [ "$REGRID" = true ] && opts+=(--rescale)
  step "AFT map -> PSI" uv run --project "$REPO_DIR" "$AFT_DIR/scripts/aftmap_to_psi.py" "$map" "${opts[@]}"
  local psi_map
  psi_map="$(grep -o '[^/]*_psi_[^/]*\.h5' "$LOG" | tail -1)"   # file written by aftmap_to_psi.py

  # Copy the templates with this run's input map, CH map name and radius.
  sed "s|^ *br0file=.*|  br0file=\"$psi_map\"|" "$TEMPLATE_DIR/pot3d.dat" >pot3d.dat
  sed -e "s|^ *ch_map_output_file=.*|  ch_map_output_file='ofm_${DATE}_${name}.h5'|" \
    -e "s|^ *ch_map_r=.*|  ch_map_r=$CH_MAP_R|" "$TEMPLATE_DIR/mapfl.in" >mapfl.in

  step "POT3D ($NP ranks)" mpirun -np "$NP" pot3d
  step "MAPFL CH map" mapfl
}

# --- run ---
printf '%sAFT far-side comparison%s  %s\n' "$BOLD" "$RESET" "$DATE"
printf '%sch_map_r = %s Rs, smoothing = %s deg, regrid to 180x360 = %s, %s MPI ranks%s\n' \
  "$DIM" "$CH_MAP_R" "$SMOOTH" "$REGRID" "$NP" "$RESET"

: >"$LOG"   # start a fresh log
printf '%slog: %s%s\n' "$DIM" "$LOG" "$RESET"

for map in "$MAP_A" "$MAP_B"; do
  [ -f "$map" ] || { printf '%sMissing AFT map:%s %s\n' "$RED" "$RESET" "$map"; exit 1; }
done

header "[1/3] $NAME_A  (without far-side)"
printf '  %s%s%s\n' "$DIM" "$MAP_A" "$RESET"
run_case "$MAP_A" "$NAME_A"

header "[2/3] $NAME_B  (with far-side)"
printf '  %s%s%s\n' "$DIM" "$MAP_B" "$RESET"
run_case "$MAP_B" "$NAME_B"

header "[3/3] figures"
mkdir -p "$FIG_DIR"
cd "$AFT_DIR"
step "CH maps" uv run --project "$REPO_DIR" scripts/plot_ch_map.py "$DATE" "$NAME_A" "$NAME_B"
step "CH on Br maps" uv run --project "$REPO_DIR" scripts/plot_ch_on_br.py "$DATE" "$NAME_A" "$NAME_B"
step "CH change map" uv run --project "$REPO_DIR" scripts/plot_ch_change.py "$DATE" "$NAME_B" "$NAME_A"   # with, without

printf '\n%sDone in %ds.%s Figures:\n' "$BOLD$GREEN" "$SECONDS" "$RESET"
for fig in ch_map ch_br ch_change; do
  printf '  %s/%s_%s.png\n' "$FIG_DIR" "$fig" "$DATE"
done

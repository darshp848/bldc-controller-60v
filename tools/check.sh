#!/usr/bin/env bash
# Rebuild the board from tools/make_pcb.py, refill zones in kicad-cli (custom rules apply) and summarise DRC.
#   bash tools/check.sh [out_dir]      writes <out_dir>/drc.json and prints counts and the first violations
set -u
# KiCad: $KICAD_BIN, else the per-user install under %LOCALAPPDATA% (no user name in the repo)
LAD="${LOCALAPPDATA:-$HOME/AppData/Local}"
command -v cygpath >/dev/null 2>&1 && LAD="$(cygpath -m "$LAD")"
K="${KICAD_BIN:-$LAD/Programs/KiCad/10.0/bin}"
R="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$R/hardware/review}"
mkdir -p "$OUT"
timeout 900 "$K/python.exe" -X utf8 "$R/tools/make_pcb.py" > "$OUT/make_pcb.log" 2>&1
rc=$?
grep -v "swig/python" "$OUT/make_pcb.log" | tail -15
if [ $rc -ne 0 ]; then echo "make_pcb.py exit $rc"; exit $rc; fi
timeout 1200 "$K/kicad-cli.exe" pcb drc --refill-zones --save-board --schematic-parity --severity-all \
    --format json -o "$OUT/drc.json" "$R/hardware/better-md80.kicad_pcb" > "$OUT/drc.log" 2>&1
echo "drc exit $?"
python -X utf8 "$R/tools/drc_summary.py" "$OUT/drc.json"

#!/usr/bin/env bash
# Rev C double-pulse sweeps, best estimate and high bracket per phase (L11 L22 M in nH; see docs/simulation.md).
#   best: FastHenry 0.5 / 0.75 mm results corrected for the raster bias measured by 'loop_revc.py validate'
#   high: uncorrected 0.5 mm (trimmed) loop and 0.75 mm gate-model values, covering the package-strap height
cd "$(dirname "$0")/.." || exit 1
run() { python -X utf8 sim/double_pulse_revc.py run "$@" > "sim/out/dp_revc_$1_$5.log" 2>&1; echo "exit $?" >> "sim/out/dp_revc_$1_$5.log"; }
run A 3.00 16.5 1.30 best &
run B 2.00 18.0 0.25 best &
# C best done
# A high done
# B high done
run C 3.22 21.7 1.14 high &
wait
echo "dp sweeps finished"

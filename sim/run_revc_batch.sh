#!/usr/bin/env bash
# Run rev C FastHenry jobs in parallel, skipping any whose result file already exists.
#   bash sim/run_revc_batch.sh "A 0.75" "B 1.0 gate" ...
# Each job writes sim/out/revc_{loop|gate}_<ph>_g<grid>.txt (result) and a .log next to it.
cd "$(dirname "$0")/.." || exit 1
for job in "$@"; do
    set -- $job
    ph=$1; g=$(printf "%.2f" "$2"); kind=loop; sfx=""
    case " $job " in *" gate "*) kind=gate;; esac
    case " $job " in *" trim "*) sfx=_trim;; esac
    res=sim/out/revc_${kind}_${ph}_g${g}${sfx}.txt
    log=sim/out/revc_${kind}_${ph}_g${g}${sfx}.log
    if [ -s "$res" ]; then echo "skip $kind $ph $g (done)"; continue; fi
    ( python -X utf8 -u sim/loop_revc.py $job > "$log" 2>&1; echo "exit $?" >> "$log" ) &
    echo "started $kind $ph $g"
    sleep 5
done
wait
echo "batch finished"

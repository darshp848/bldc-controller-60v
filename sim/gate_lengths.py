"""Routed length of each gate-drive net and its return (KiCad python), for the gate inductance in
sim/double_pulse_revc.py.   <KiCad python> sim/gate_lengths.py hardware/better-md80.kicad_pcb"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
tot = {}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        continue
    n = t.GetNetname().rsplit("/", 1)[-1]
    if n.startswith(("GH", "GL", "SH", "SL")):
        L, layers, w = tot.get(n, (0.0, set(), set()))
        tot[n] = (L + mm(t.GetLength()), layers | {b.GetLayerName(t.GetLayer())}, w | {round(mm(t.GetWidth()), 2)})
for n in sorted(tot):
    L, layers, w = tot[n]
    print("%-8s %6.1f mm  layers %s  widths %s" % (n, L, ",".join(sorted(layers)), sorted(w)))

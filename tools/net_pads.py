"""List each net's pads (ref.pad side x y) and whether the net already has tracks, for planning hand routes.
  <KiCad python> tools/net_pads.py <board.kicad_pcb> [--skip=GND,VBUS] [--only-unrouted]
"""
import collections
import sys

import pcbnew

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[1:] if a.startswith("--"))
skip = set(opt.get("skip", "").split(","))
b = pcbnew.LoadBoard(args[0])
mm = pcbnew.ToMM
pads = collections.defaultdict(list)
for f in b.GetFootprints():
    side = "B" if f.IsFlipped() else "F"
    for p in f.Pads():
        n = p.GetNetname()
        if n and not n.startswith("unconnected"):
            pads[n].append(f"{f.GetReference()}.{p.GetNumber()}{side}({mm(p.GetPosition().x):.2f},{mm(p.GetPosition().y):.2f})")
routed = {t.GetNetname() for t in b.GetTracks()}
for n in sorted(pads):
    if n in skip or len(pads[n]) < 2:
        continue
    if "only-unrouted" in opt and n in routed:
        continue
    print(f"{n:14s} {'R' if n in routed else '-'} " + " ".join(pads[n]))
